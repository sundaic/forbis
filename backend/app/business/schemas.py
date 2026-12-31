"""Request and response models of the seller side (tag mitra)."""

from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.core.schemas import Input, Name, Output, Phone
from app.core.time import WibDateTime

Nik = Annotated[str, StringConstraints(pattern=r"^[0-9]{16}$")]
Nib = Annotated[str, StringConstraints(pattern=r"^[0-9]{13}$")]
HalalNo = Annotated[str, StringConstraints(min_length=5, max_length=60)]
Place = Annotated[str, StringConstraints(min_length=2, max_length=100)]
Address = Annotated[str, StringConstraints(min_length=10, max_length=500)]
Description = Annotated[str, StringConstraints(min_length=10, max_length=2000)]
ShortText = Annotated[str, StringConstraints(min_length=2, max_length=200)]
BankName = Annotated[str, StringConstraints(min_length=2, max_length=60)]
BankAccount = Annotated[str, StringConstraints(pattern=r"^[0-9]{5,30}$")]
OtpCode = Annotated[str, StringConstraints(min_length=4, max_length=10)]
FileId = Annotated[int, Field(ge=1)]
ChecklistItem = Literal["infaq", "pencairan", "terlarang", "sanksi"]


class IdentityIn(Input):
    legal_name: Name
    nik: Nik
    birth_place: Place
    birth_date: date
    address: Address
    ktp_file_id: FileId
    selfie_file_id: FileId


class AlumniIn(Input):
    pesantren: Annotated[str, StringConstraints(min_length=2, max_length=150)]
    batch_year: Annotated[int, Field(ge=1950, le=2100)]
    reference_name: Name
    reference_phone: Phone


class BusinessIn(Input):
    name: Name
    category_id: FileId
    description: Description
    city: Place
    whatsapp: Phone
    nib: Nib | None = None
    halal_cert_no: HalalNo | None = None
    logo_file_id: FileId | None = None


class BankIn(Input):
    bank_name: BankName
    bank_account: BankAccount
    bank_holder: Name


class BankChangeIn(BankIn):
    otp_code: OtpCode


class SubmitIn(Input):
    declarations: Literal[True]
    terms_version: Annotated[str, StringConstraints(min_length=1, max_length=20)]
    privacy_version: Annotated[str, StringConstraints(min_length=1, max_length=20)]


class SignIn(Input):
    version_id: FileId
    signed_name: Name
    checklist: Annotated[list[ChecklistItem], Field(min_length=4, max_length=4)]
    otp_code: OtpCode

    @model_validator(mode="after")
    def all_items_checked(self) -> Self:
        if len(set(self.checklist)) != 4:
            raise ValueError("Semua poin perjanjian wajib dicentang")
        return self


class BusinessPatch(Input):
    name: Name | None = None
    category_id: FileId | None = None
    description: Description | None = None
    city: Place | None = None
    service_area: ShortText | None = None
    open_hours: ShortText | None = None
    whatsapp: Phone | None = None
    logo_file_id: FileId | None = None
    nib: Nib | None = None
    halal_cert_no: HalalNo | None = None
    is_open: bool | None = None

    @model_validator(mode="after")
    def required_fields_stay_filled(self) -> Self:
        for field in ("name", "category_id", "description", "city", "whatsapp", "is_open"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} tidak boleh kosong")
        return self


class IdentityOut(Output):
    legal_name: str | None
    nik_masked: str | None
    birth_place: str | None
    birth_date: date | None
    address: str | None
    ktp_file_id: int | None
    selfie_file_id: int | None


class AlumniOut(BaseModel):
    pesantren: str | None
    batch_year: int | None
    reference_name: str | None
    reference_phone: str | None


class ProfileOut(BaseModel):
    name: str | None
    category_id: int | None
    description: str | None
    city: str | None
    whatsapp: str | None
    nib: str | None
    halal_cert_no: str | None
    logo_file_id: int | None
    logo_url: str | None


class BankOut(BaseModel):
    bank_name: str | None
    bank_account: str | None
    bank_holder: str | None


class ApplicationOut(BaseModel):
    status: str
    review_notes: dict[str, str] | None
    identity: IdentityOut
    alumni: AlumniOut
    business: ProfileOut
    bank: BankOut
    submitted_at: WibDateTime | None
    nib_deadline_at: WibDateTime | None


class SignatureOut(BaseModel):
    party: str
    signed_name: str
    signed_at: WibDateTime


class AgreementOut(BaseModel):
    version_id: int
    version: str
    sha256: str
    content_html: str
    signatures: list[SignatureOut]
    download_url: str


class MyBusinessOut(BaseModel):
    id: int
    status: str
    name: str | None
    slug: str | None
    category_id: int | None
    description: str | None
    city: str | None
    service_area: str | None
    open_hours: str | None
    whatsapp: str | None
    logo_file_id: int | None
    logo_url: str | None
    is_open: bool
    nib: str | None
    nib_verified_at: WibDateTime | None
    nib_deadline_at: WibDateTime | None
    halal_cert_no: str | None
    halal_verified_at: WibDateTime | None
    alumni_verified: bool
    payout_hold_until: WibDateTime | None
    bank: BankOut


class BankHistoryOut(Output):
    id: int
    old_bank_name: str | None
    old_bank_account: str | None
    old_bank_holder: str | None
    new_bank_name: str
    new_bank_account: str
    new_bank_holder: str
    created_at: WibDateTime


class ActionItem(BaseModel):
    code: str
    message: str
    count: int | None = None


class DashboardOut(BaseModel):
    status: str
    is_open: bool
    actions: list[ActionItem]
