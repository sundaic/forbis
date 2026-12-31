from typing import Annotated, Literal

from email_validator import EmailNotValidError, validate_email
from pydantic import AfterValidator, Field, StringConstraints, field_validator

from app.core.enums import BusinessStatus, ConsentDoc, OtpPurpose
from app.core.schemas import Input, Name, Output, Phone
from app.core.time import WibDateTime


def _normalize_email(value: str) -> str:
    try:
        # test_environment only additionally allows the reserved ".test" domain.
        result = validate_email(value, check_deliverability=False, test_environment=True)
    except EmailNotValidError as error:
        raise ValueError("Alamat email tidak valid") from error
    return result.normalized.lower()


Email = Annotated[str, StringConstraints(max_length=254), AfterValidator(_normalize_email)]
Code = Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$")]
Version = Annotated[str, StringConstraints(min_length=1, max_length=20)]
DeviceName = Annotated[str, StringConstraints(max_length=100)]


class OtpRequestIn(Input):
    email: Email
    name: Name | None = None
    phone: Phone | None = None


class OtpVerifyIn(Input):
    email: Email
    code: Code
    device_name: DeviceName | None = None
    terms_version: Version
    privacy_version: Version


class TotpVerifyIn(Input):
    challenge: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    code: Code
    device_name: DeviceName | None = None


class ProfileIn(Input):
    name: Name | None = None
    phone: Phone | None = None
    address: Annotated[str, StringConstraints(max_length=500)] | None = None
    city: Annotated[str, StringConstraints(max_length=100)] | None = None
    postal_code: Annotated[str, StringConstraints(pattern=r"^[0-9]{5}$")] | None = None

    @field_validator("name")
    @classmethod
    def name_cannot_be_cleared(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Nama wajib diisi")
        return value


class MeOtpIn(Input):
    purpose: Literal[OtpPurpose.AGREEMENT_SIGN, OtpPurpose.BANK_CHANGE]


class EmailChangeIn(Input):
    new_email: Email


class EmailConfirmIn(Input):
    old_code: Code
    new_code: Code


class ConsentIn(Input):
    document: ConsentDoc
    version: Version


class OtpSentOut(Output):
    expires_in: int
    retry_after: int = Field(description="Detik sebelum boleh meminta kode lagi")


class BusinessRefOut(Output):
    id: int
    status: BusinessStatus


class PendingConsentOut(Output):
    document: ConsentDoc
    version: str


class MeOut(Output):
    id: int
    name: str
    email: str
    phone: str | None
    role: str
    address: str | None
    city: str | None
    postal_code: str | None
    business: BusinessRefOut | None
    pending_consents: list[PendingConsentOut]


class SessionOut(Output):
    token: str
    expires_at: WibDateTime
    user: MeOut


class ChallengeOut(Output):
    totp_required: Literal[True] = True
    challenge: str


class UserOut(Output):
    user: MeOut


class DeviceOut(Output):
    id: int
    client: str
    device_name: str | None
    ip: str
    user_agent: str
    created_at: WibDateTime
    last_seen_at: WibDateTime
    current: bool


class LegalOut(Output):
    version: str
    content: str
