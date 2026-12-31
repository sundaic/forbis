from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import BusinessStatus, Party
from app.models.base import Base, Created, Timestamps, fk, one_of


class Business(Timestamps, Base):
    __tablename__ = "businesses"
    __table_args__ = (one_of("status", BusinessStatus),)

    owner_id: Mapped[int] = mapped_column(fk("users.id"), unique=True)
    status: Mapped[str] = mapped_column(String(20), default=BusinessStatus.DRAF, index=True)
    category_id: Mapped[int | None] = mapped_column(fk("categories.id"))
    name: Mapped[str | None] = mapped_column(String(100))
    slug: Mapped[str | None] = mapped_column(String(120), unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(100))
    service_area: Mapped[str | None] = mapped_column(String(200))
    open_hours: Mapped[str | None] = mapped_column(String(200))
    logo_file_id: Mapped[int | None] = mapped_column(fk("files.id"))
    whatsapp: Mapped[str | None] = mapped_column(String(20))
    pesantren: Mapped[str | None] = mapped_column(String(150))
    batch_year: Mapped[int | None]
    bank_name: Mapped[str | None] = mapped_column(String(60))
    bank_account: Mapped[str | None] = mapped_column(String(40))
    bank_holder: Mapped[str | None] = mapped_column(String(100))
    nib: Mapped[str | None] = mapped_column(String(30))
    nib_verified_at: Mapped[datetime | None]
    nib_deadline_at: Mapped[datetime | None]
    halal_cert_no: Mapped[str | None] = mapped_column(String(60))
    halal_verified_at: Mapped[datetime | None]
    is_open: Mapped[bool] = mapped_column(default=True)
    review_notes: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    submitted_at: Mapped[datetime | None]
    approved_at: Mapped[datetime | None]
    alumni_verified_at: Mapped[datetime | None]
    payout_hold_until: Mapped[datetime | None]
    manual_hold_at: Mapped[datetime | None]
    manual_hold_reason: Mapped[str | None] = mapped_column(String(300))
    termination_requested_at: Mapped[datetime | None]
    ended_at: Mapped[datetime | None]
    wizard_reminded_at: Mapped[datetime | None]


class SellerIdentity(Timestamps, Base):
    __tablename__ = "seller_identities"

    business_id: Mapped[int] = mapped_column(fk("businesses.id"), unique=True)
    nik_encrypted: Mapped[str | None]
    nik_hmac: Mapped[str | None] = mapped_column(String(64), unique=True)
    legal_name: Mapped[str | None] = mapped_column(String(100))
    birth_place: Mapped[str | None] = mapped_column(String(100))
    birth_date: Mapped[date | None]
    address: Mapped[str | None] = mapped_column(String(500))
    ktp_file_id: Mapped[int | None] = mapped_column(fk("files.id"))
    selfie_file_id: Mapped[int | None] = mapped_column(fk("files.id"))
    reference_name: Mapped[str | None] = mapped_column(String(100))
    reference_phone: Mapped[str | None] = mapped_column(String(20))


class BankHistory(Created, Base):
    __tablename__ = "business_bank_history"

    business_id: Mapped[int] = mapped_column(fk("businesses.id"), index=True)
    changed_by: Mapped[int] = mapped_column(fk("users.id"))
    old_bank_name: Mapped[str | None] = mapped_column(String(60))
    old_bank_account: Mapped[str | None] = mapped_column(String(40))
    old_bank_holder: Mapped[str | None] = mapped_column(String(100))
    new_bank_name: Mapped[str] = mapped_column(String(60))
    new_bank_account: Mapped[str] = mapped_column(String(40))
    new_bank_holder: Mapped[str] = mapped_column(String(100))
    otp_id: Mapped[int | None]


class AgreementVersion(Created, Base):
    __tablename__ = "agreement_versions"

    version: Mapped[str] = mapped_column(String(20), unique=True)
    content: Mapped[str] = mapped_column(Text)  # rendered markdown, immutable once published
    sha256: Mapped[str] = mapped_column(String(64))
    published_at: Mapped[datetime]
    deadline_at: Mapped[datetime | None]


class AgreementSignature(Created, Base):
    __tablename__ = "agreement_signatures"
    __table_args__ = (
        one_of("party", Party),
        UniqueConstraint("version_id", "business_id", "party"),
    )

    version_id: Mapped[int] = mapped_column(fk("agreement_versions.id"))
    business_id: Mapped[int] = mapped_column(fk("businesses.id"))
    party: Mapped[str] = mapped_column(String(10))
    signer_id: Mapped[int] = mapped_column(fk("users.id"))
    signed_name: Mapped[str] = mapped_column(String(100))
    checklist: Mapped[list[str] | None] = mapped_column(JSON)
    otp_id: Mapped[int]
    ip: Mapped[str] = mapped_column(String(45))
    user_agent: Mapped[str] = mapped_column(String(300), default="")


class AgreementDocument(Created, Base):
    __tablename__ = "agreement_documents"
    __table_args__ = (UniqueConstraint("version_id", "business_id"),)

    version_id: Mapped[int] = mapped_column(fk("agreement_versions.id"))
    business_id: Mapped[int] = mapped_column(fk("businesses.id"))
    file_id: Mapped[int] = mapped_column(fk("files.id"))
    sha256: Mapped[str] = mapped_column(String(64))
    stamped_at: Mapped[datetime | None]
    stamped_by: Mapped[int | None] = mapped_column(fk("users.id"))
