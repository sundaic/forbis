"""Business rules used by more than one module."""

from datetime import timedelta

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.auth import revoke_sessions
from app.core.constants import PAYOUT_HOLD_HOURS
from app.core.enums import (
    Account,
    BusinessStatus,
    OrderStatus,
    Party,
    PayoutStatus,
    RefundStatus,
)
from app.core.time import now_utc
from app.ledger import service as ledger
from app.models import (
    AgreementSignature,
    AgreementVersion,
    Business,
    EmailOtp,
    Order,
    Payout,
    Refund,
    User,
)

CLOSED_ORDERS = (OrderStatus.SELESAI, OrderStatus.BATAL, OrderStatus.DIREFUND)


def has_marketplace_activity(session: Session, user_id: int) -> bool:
    """A buyer or seller account must not become an admin: it could rule on its own case."""
    return bool(
        session.scalar(select(Order.id).where(Order.buyer_id == user_id).limit(1))
        or session.scalar(select(Business.id).where(Business.owner_id == user_id))
    )


def latest_agreement(session: Session) -> AgreementVersion | None:
    return session.scalar(
        select(AgreementVersion)
        .where(AgreementVersion.published_at <= now_utc())
        .order_by(AgreementVersion.published_at.desc(), AgreementVersion.id.desc())
        .limit(1)
    )


def order_block(session: Session, business: Business) -> tuple[str, str] | None:
    """Why this business cannot take a new order, as (error code, message), or None."""
    if business.status != BusinessStatus.AKTIF:
        return "CONFLICT", "Usaha tidak aktif"
    if session.scalar(
        select(User.id).where(User.id == business.owner_id, User.disabled_at.is_not(None))
    ):
        return "CONFLICT", "Usaha tidak aktif"
    if not business.is_open:
        return "CONFLICT", "Usaha sedang tutup sementara"
    if (
        business.nib is None
        and business.nib_deadline_at is not None
        and business.nib_deadline_at < now_utc()
    ):
        return "CONFLICT", "Legalitas usaha belum dilengkapi"
    version = latest_agreement(session)
    if version and version.deadline_at and version.deadline_at < now_utc():
        signed = session.scalar(
            select(AgreementSignature.id).where(
                AgreementSignature.version_id == version.id,
                AgreementSignature.business_id == business.id,
                AgreementSignature.party == Party.SELLER,
            )
        )
        if signed is None:
            return "AGREEMENT_NOT_ACCEPTED", "Penjual belum menyetujui perjanjian terbaru"
    return None


def hold_payouts(business: Business) -> None:
    """Automatic hold after a bank or email change; never shortens an existing one."""
    until = now_utc() + timedelta(hours=PAYOUT_HOLD_HOURS)
    if business.payout_hold_until is None or business.payout_hold_until < until:
        business.payout_hold_until = until


def business_obligations(session: Session, business_id: int) -> list[str]:
    """What still has to be settled before a business can end."""
    found = []
    if session.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.business_id == business_id, Order.status.not_in(CLOSED_ORDERS))
    ):
        found.append("order belum selesai")
    if session.scalar(
        select(func.count())
        .select_from(Refund)
        .join(Order, Order.id == Refund.order_id)
        .where(Order.business_id == business_id, Refund.status != RefundStatus.TERKIRIM)
    ):
        found.append("refund belum terkirim")
    if session.scalar(
        select(Payout.id).where(
            Payout.business_id == business_id, Payout.status == PayoutStatus.DIPROSES
        )
    ):
        found.append("pencairan sedang diproses")
    if ledger.balance(session, Account.PENJUAL, business_id) != 0:
        found.append("saldo belum nol")
    return found


def account_obligations(session: Session, user_id: int) -> list[str]:
    found = []
    if session.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.buyer_id == user_id, Order.status.not_in(CLOSED_ORDERS))
    ):
        found.append("pesanan Anda belum selesai")
    if session.scalar(
        select(func.count())
        .select_from(Refund)
        .join(Order, Order.id == Refund.order_id)
        .where(Order.buyer_id == user_id, Refund.status != RefundStatus.TERKIRIM)
    ):
        found.append("refund Anda belum selesai")
    business = session.scalar(select(Business).where(Business.owner_id == user_id))
    if business is not None:
        if business.status in (
            BusinessStatus.MENUNGGU_REVIEW,
            BusinessStatus.MENUNGGU_TTD,
            BusinessStatus.AKTIF,
            BusinessStatus.DITANGGUHKAN,
        ):
            found.append("usaha masih terdaftar")
        found.extend(business_obligations(session, business.id))
    return found


def anonymize(session: Session, user: User) -> None:
    """Removes personal data but keeps financial records. Check obligations first."""
    session.execute(
        delete(EmailOtp).where(or_(EmailOtp.user_id == user.id, EmailOtp.email == user.email))
    )
    user.name = "Pengguna dihapus"
    user.email = f"deleted+{user.id}@invalid"
    user.phone = user.address = user.city = user.postal_code = None
    user.totp_secret = user.totp_last_step = None
    user.disabled_at = now_utc()
    business = session.scalar(select(Business).where(Business.owner_id == user.id))
    if business is not None:
        business.status = BusinessStatus.BERAKHIR
        business.ended_at = now_utc()
    revoke_sessions(session, user.id)
