"""Business rules shared by the seller router, the admin routers and the jobs."""

import re
import unicodedata
from datetime import date, datetime

from sqlalchemy import CursorResult, select, update
from sqlalchemy.orm import Session

from app.core import crypto, mail, rules
from app.core.audit import audit
from app.core.config import Settings
from app.core.constants import NIB_GRACE_MONTHS
from app.core.enums import BusinessStatus as B
from app.core.enums import OrderStatus
from app.core.errors import conflict, invalid
from app.core.files import disk_path
from app.core.time import WIB, add_months_wib, now_utc
from app.models import Business, Order, SellerIdentity, StoredFile, User
from app.order import state

MIN_SELLER_AGE = 18
NIK_TAKEN_MESSAGE = "Data identitas tidak dapat digunakan. Hubungi kami bila ini keliru."


def move(session: Session, business: Business, to: B, *sources: B, **values: object) -> None:
    """Conditional status change: a concurrent request that already moved it makes this fail."""
    session.flush()
    result = session.execute(
        update(Business)
        .where(Business.id == business.id, Business.status.in_(sources))
        .values(status=to, **values)
        .execution_options(synchronize_session=False)
    )
    assert isinstance(result, CursorResult)  # noqa: S101 - narrows the type for mypy
    if result.rowcount != 1:
        raise conflict(f"Status usaha ({business.status}) tidak memungkinkan tindakan ini")
    session.refresh(business)


def notify(session: Session, user_id: int, template: str, subject: str, text: str) -> None:
    user = session.get_one(User, user_id)
    if user.disabled_at is None:
        mail.enqueue(session, user.email, template, subject, text)


def age_on_today(birth_date: date) -> int:
    today = now_utc().astimezone(WIB).date()
    before_birthday = (today.month, today.day) < (birth_date.month, birth_date.day)
    return today.year - birth_date.year - before_birthday


def check_birth_date(birth_date: date) -> None:
    if birth_date.year < 1900 or age_on_today(birth_date) < MIN_SELLER_AGE:
        raise invalid("birth_date", f"Pendaftar minimal berusia {MIN_SELLER_AGE} tahun")


def nik_hmac(settings: Settings, nik: str) -> str:
    return crypto.hmac_hex(settings.nik_hmac_key.get_secret_value(), nik)


def nik_in_use(session: Session, hashed: str, business_id: int | None) -> bool:
    owner = session.scalar(
        select(SellerIdentity.business_id).where(SellerIdentity.nik_hmac == hashed)
    )
    return owner is not None and owner != business_id


def set_nib(business: Business, nib: str | None) -> None:
    """A changed number is unverified; removing it cannot escape the legalisation deadline."""
    if nib != business.nib:
        business.nib = nib
        business.nib_verified_at = None
    if nib is None and business.nib_deadline_at is None and business.submitted_at is not None:
        business.nib_deadline_at = add_months_wib(business.submitted_at, NIB_GRACE_MONTHS)


def set_halal(business: Business, halal_cert_no: str | None) -> None:
    if halal_cert_no != business.halal_cert_no:
        business.halal_cert_no = halal_cert_no
        business.halal_verified_at = None


def unique_slug(session: Session, name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")[:100] or "usaha"
    taken = set(session.scalars(select(Business.slug).where(Business.slug.startswith(base))))
    slug, number = base, 1
    while slug in taken:
        number += 1
        slug = f"{base}-{number}"
    return slug


def halt_orders(session: Session, business: Business, actor_id: int, reason: str) -> None:
    """Suspension: unpaid orders are cancelled, paid ones become disputes for an admin."""
    orders = session.scalars(
        select(Order)
        .where(
            Order.business_id == business.id,
            Order.status.in_([*state.UNPAID, OrderStatus.DIBAYAR, OrderStatus.DIKIRIM]),
        )
        .order_by(Order.id)
    ).all()
    note = f"Usaha ditangguhkan: {reason}"[:500]
    for order in orders:
        if order.status in state.UNPAID:
            state.transition(session, order, OrderStatus.BATAL, actor_id=actor_id, reason=note)
            outcome = "dibatalkan. Jangan lakukan pembayaran untuk pesanan ini."
        else:
            state.open_dispute(session, order, opened_by=actor_id, reason=note)
            outcome = "masuk komplain dan akan diputuskan oleh admin."
        notify(
            session,
            order.buyer_id,
            "order_halted",
            f"Pesanan #{order.id} terdampak penangguhan usaha",
            f"Pesanan #{order.id} {outcome}",
        )


def suspend(session: Session, business: Business, actor_id: int, reason: str) -> None:
    move(session, business, B.DITANGGUHKAN, B.AKTIF, review_notes={"suspend": reason})
    halt_orders(session, business, actor_id, reason)
    notify(
        session,
        business.owner_id,
        "business_suspended",
        "Usaha Anda ditangguhkan",
        f"Usaha {business.name} ditangguhkan.\nAlasan: {reason}\n"
        "Anda dapat mengajukan keberatan lewat menu Bantuan.",
    )


def end_business(
    session: Session, business: Business, actor_id: int | None, *sources: B, ip: str | None = None
) -> None:
    move(session, business, B.BERAKHIR, *sources, ended_at=now_utc())
    audit(session, actor_id, "business.ended", f"business:{business.id}", ip=ip)
    notify(
        session,
        business.owner_id,
        "business_ended",
        "Kemitraan telah berakhir",
        f"Usaha {business.name} sudah berakhir dan tidak tampil lagi di Forbis.",
    )


def finalize_termination(session: Session, business: Business) -> bool:
    if (
        business.status != B.DITANGGUHKAN
        or business.termination_requested_at is None
        or rules.business_obligations(session, business.id)
    ):
        return False
    end_business(session, business, None, B.DITANGGUHKAN)
    return True


def delete_identity(session: Session, identity: SellerIdentity) -> list[StoredFile]:
    """Deletes the rows; the caller unlinks the returned files after the commit."""
    ids = [i for i in (identity.ktp_file_id, identity.selfie_file_id) if i is not None]
    session.delete(identity)
    session.flush()
    return delete_files(session, ids)


def delete_files(session: Session, ids: list[int]) -> list[StoredFile]:
    stored = list(session.scalars(select(StoredFile).where(StoredFile.id.in_(ids))))
    for row in stored:
        session.delete(row)
    return stored


def unlink(settings: Settings, stored: list[StoredFile]) -> None:
    for row in stored:
        disk_path(settings, row).unlink(missing_ok=True)


def is_older_than(value: datetime, months: int) -> bool:
    return add_months_wib(value, months) < now_utc()
