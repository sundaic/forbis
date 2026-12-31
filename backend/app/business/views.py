"""Response builders of the seller side."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.business import agreement
from app.business.schemas import (
    ActionItem,
    AgreementOut,
    AlumniOut,
    ApplicationOut,
    BankOut,
    IdentityOut,
    MyBusinessOut,
    ProfileOut,
)
from app.core import crypto, files, rules
from app.core.config import Settings
from app.core.enums import BusinessStatus as B
from app.core.enums import OrderStatus, Party
from app.core.time import now_utc
from app.models import AgreementVersion, Business, Order, SellerIdentity, StoredFile


def logo_url(session: Session, settings: Settings, business: Business) -> str | None:
    logo = session.get(StoredFile, business.logo_file_id) if business.logo_file_id else None
    return files.media_url(settings, logo)


def bank_out(business: Business) -> BankOut:
    return BankOut(
        bank_name=business.bank_name,
        bank_account=business.bank_account,
        bank_holder=business.bank_holder,
    )


def application_out(session: Session, settings: Settings, business: Business) -> ApplicationOut:
    session.flush()
    identity = session.scalar(
        select(SellerIdentity).where(SellerIdentity.business_id == business.id)
    ) or SellerIdentity(business_id=business.id)
    masked = None
    if identity.nik_encrypted:
        masked = "*" * 12 + crypto.decrypt_text(settings, identity.nik_encrypted)[-4:]
    return ApplicationOut(
        status=business.status,
        review_notes=business.review_notes,
        identity=IdentityOut(
            legal_name=identity.legal_name,
            nik_masked=masked,
            birth_place=identity.birth_place,
            birth_date=identity.birth_date,
            address=identity.address,
            ktp_file_id=identity.ktp_file_id,
            selfie_file_id=identity.selfie_file_id,
        ),
        alumni=AlumniOut(
            pesantren=business.pesantren,
            batch_year=business.batch_year,
            reference_name=identity.reference_name,
            reference_phone=identity.reference_phone,
        ),
        business=ProfileOut(
            name=business.name,
            category_id=business.category_id,
            description=business.description,
            city=business.city,
            whatsapp=business.whatsapp,
            nib=business.nib,
            halal_cert_no=business.halal_cert_no,
            logo_file_id=business.logo_file_id,
            logo_url=logo_url(session, settings, business),
        ),
        bank=bank_out(business),
        submitted_at=business.submitted_at,
        nib_deadline_at=business.nib_deadline_at,
    )


def agreement_out(
    session: Session, settings: Settings, business: Business, version: AgreementVersion
) -> AgreementOut:
    base = settings.public_base_url.rstrip("/")
    return AgreementOut(
        version_id=version.id,
        version=version.version,
        sha256=version.sha256,
        content_html=agreement.to_html(agreement.content_for(version, business.id)),
        signatures=[
            agreement.signature_out(row)
            for row in agreement.signatures_of(session, version.id, business.id)
        ],
        download_url=f"{base}/api/v1/me/business/agreement/file",
    )


def my_business_out(session: Session, settings: Settings, business: Business) -> MyBusinessOut:
    session.flush()
    return MyBusinessOut(
        id=business.id,
        status=business.status,
        name=business.name,
        slug=business.slug,
        category_id=business.category_id,
        description=business.description,
        city=business.city,
        service_area=business.service_area,
        open_hours=business.open_hours,
        whatsapp=business.whatsapp,
        logo_file_id=business.logo_file_id,
        logo_url=logo_url(session, settings, business),
        is_open=business.is_open,
        nib=business.nib,
        nib_verified_at=business.nib_verified_at,
        nib_deadline_at=business.nib_deadline_at,
        halal_cert_no=business.halal_cert_no,
        halal_verified_at=business.halal_verified_at,
        alumni_verified=business.alumni_verified_at is not None,
        payout_hold_until=business.payout_hold_until,
        bank=bank_out(business),
    )


ORDER_ACTIONS = (
    (OrderStatus.DIAJUKAN, "orders_to_offer", "Pesanan menunggu penawaran Anda"),
    (OrderStatus.DIBAYAR, "orders_to_ship", "Pesanan dibayar, segera kirim atau kerjakan"),
    (OrderStatus.KOMPLAIN, "open_disputes", "Komplain perlu ditanggapi"),
)


def actions_for(session: Session, business: Business) -> list[ActionItem]:
    rows = session.execute(
        select(Order.status, func.count())
        .where(Order.business_id == business.id)
        .group_by(Order.status)
    )
    counts: dict[str, int] = {status: count for status, count in rows}
    actions = [
        ActionItem(code=code, message=message, count=counts[status])
        for status, code, message in ORDER_ACTIONS
        if counts.get(status)
    ]
    if business.status == B.DITANGGUHKAN:
        actions.append(ActionItem(code="suspended", message="Usaha Anda sedang ditangguhkan"))
    block = rules.order_block(session, business)
    if block and block[0] == "AGREEMENT_NOT_ACCEPTED":
        actions.append(
            ActionItem(
                code="agreement_required",
                message="Setujui perjanjian terbaru agar bisa menerima pesanan",
            )
        )
    else:
        version = rules.latest_agreement(session)
        if version and not any(
            row.party == Party.SELLER
            for row in agreement.signatures_of(session, version.id, business.id)
        ):
            actions.append(
                ActionItem(code="agreement_pending", message="Ada perjanjian versi baru")
            )
    if business.nib is None:
        actions.append(ActionItem(code="nib_missing", message="Lengkapi NIB usaha Anda"))
    if business.payout_hold_until and business.payout_hold_until > now_utc():
        actions.append(ActionItem(code="payout_held", message="Pencairan sedang ditahan"))
    if not business.is_open:
        actions.append(ActionItem(code="shop_closed", message="Usaha sedang tutup sementara"))
    return actions
