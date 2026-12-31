"""Request and response models of the admin endpoints for partners, users and agreements."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.auth.schemas import Email
from app.business.schemas import (
    Address,
    BankOut,
    Description,
    FileId,
    Nik,
    OtpCode,
    Place,
    SignatureOut,
)
from app.core.enums import Role
from app.core.schemas import Input, Name, Output, Phone, Reason
from app.core.time import WibDateTime

Note = Annotated[str, StringConstraints(min_length=3, max_length=500)]
Step = Literal["identity", "alumni", "business", "bank"]


class ReviseIn(Input):
    notes: Annotated[dict[Step, Note], Field(min_length=1)]


class ApproveIn(Input):
    alumni_verified: bool


class ReasonIn(Input):
    reason: Reason


class HalalIn(Input):
    verified: bool
    reason: Reason | None = None


class CountersignIn(Input):
    version_id: FileId
    signed_name: Name
    otp_code: OtpCode


class BusinessCorrectionIn(Input):
    name: Name | None = None
    description: Description | None = None
    category_id: FileId | None = None
    reason: Reason


class IdentityCorrectionIn(Input):
    legal_name: Name | None = None
    nik: Nik | None = None
    birth_place: Place | None = None
    birth_date: date | None = None
    address: Address | None = None
    reason: Reason


class AdminUserIn(Input):
    name: Name
    email: Email
    phone: Phone
    role: Role

    @model_validator(mode="after")
    def admin_roles_only(self) -> "AdminUserIn":
        if self.role == Role.USER:
            raise ValueError("Hanya role admin yang bisa dibuat di sini")
        return self


class RoleIn(Input):
    role: Role
    reason: Reason


class ChangeEmailIn(Input):
    new_email: Email
    reason: Reason


class UserPatchIn(Input):
    name: Name | None = None
    phone: Phone | None = None
    reason: Reason


class DocumentIn(Input):
    file_id: FileId


class OwnerOut(Output):
    id: int
    name: str
    email: str


class AdminBusinessSummary(BaseModel):
    id: int
    status: str
    name: str | None
    slug: str | None
    city: str | None
    owner: OwnerOut
    submitted_at: WibDateTime | None
    created_at: WibDateTime


class AdminSignatureOut(SignatureOut):
    version_id: int


class AdminBusinessOut(AdminBusinessSummary):
    category_id: int | None
    description: str | None
    whatsapp: str | None
    logo_url: str | None
    pesantren: str | None
    batch_year: int | None
    bank: BankOut
    nib: str | None
    nib_verified_at: WibDateTime | None
    nib_deadline_at: WibDateTime | None
    halal_cert_no: str | None
    halal_verified_at: WibDateTime | None
    alumni_verified_at: WibDateTime | None
    approved_at: WibDateTime | None
    review_notes: dict[str, str] | None
    termination_requested_at: WibDateTime | None
    signatures: list[AdminSignatureOut]


class AdminIdentityOut(BaseModel):
    legal_name: str | None
    nik: str | None
    birth_place: str | None
    birth_date: date | None
    address: str | None
    reference_name: str | None
    reference_phone: str | None
    has_ktp: bool
    has_selfie: bool


class UserBusinessOut(Output):
    id: int
    status: str


class AdminUserSummary(BaseModel):
    id: int
    name: str
    email: str
    phone: str | None
    role: str
    disabled_at: WibDateTime | None
    created_at: WibDateTime
    business: UserBusinessOut | None


class AdminUserOut(AdminUserSummary):
    address: str | None
    city: str | None
    postal_code: str | None
    email_verified_at: WibDateTime | None
    active_sessions: int


class AgreementSummary(BaseModel):
    id: int
    version: str
    sha256: str
    published_at: WibDateTime
    deadline_at: WibDateTime | None
    seller_signed: int
    countersigned: int


class AgreementPartnerOut(BaseModel):
    business_id: int
    name: str | None
    status: str
    seller_signed_at: WibDateTime | None
    forbis_signed_at: WibDateTime | None
    document_file_id: int | None


class AgreementDetail(AgreementSummary):
    content_html: str
    businesses: list[AgreementPartnerOut]


class DocumentOut(BaseModel):
    version_id: int
    business_id: int
    file_id: int
    sha256: str
    stamped_at: WibDateTime
