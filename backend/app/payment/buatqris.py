"""BuatQris HTTP client. Never call it while holding a write transaction.

Errors carry only the action and the failure type, so secrets never reach the logs.
"""

from typing import Any, Literal

import httpx2
from pydantic import AwareDatetime, BaseModel, Field, ValidationError

from app.core.config import Settings

TIMEOUT_SECONDS = 10
# Tests put a fake provider here.
transport: httpx2.BaseTransport | None = None


class ProviderError(Exception):
    pass


class CreatedQr(BaseModel):
    transaction_id: str = Field(min_length=1, max_length=64)
    amount: int
    total_amount: int = Field(gt=0)
    amount_uniq: int = Field(ge=0)
    admin_fee: int = Field(ge=0)
    credit_amount: int = Field(ge=0)
    qr_url: str = Field(max_length=500, pattern=r"^https://")
    expired_at: AwareDatetime


class CheckedStatus(BaseModel):
    transaction_id: str
    status: Literal["pending", "success", "expired", "failed"]
    amount: int
    total_amount: int | None = Field(None, gt=0)
    admin_fee: int | None = Field(None, ge=0)
    credit_amount: int | None = Field(None, ge=0)


def _call[T: BaseModel](
    settings: Settings, action: str, fields: dict[str, Any], model: type[T]
) -> T:
    form = {
        "account_id": settings.buatqris_account_id,
        "secret_token": settings.buatqris_secret_token.get_secret_value(),
        "action": action,
        **fields,
    }
    try:
        with httpx2.Client(timeout=TIMEOUT_SECONDS, transport=transport) as client:
            response = client.post(settings.buatqris_base_url, data=form)
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict) or body.get("success") is not True:
            raise ProviderError(f"{action}: ditolak penyedia")
        return model.model_validate(body.get("data"))
    except (httpx2.HTTPError, ValueError, ValidationError) as error:
        raise ProviderError(f"{action}: {type(error).__name__}") from None


def create_qris(settings: Settings, amount: int, description: str) -> CreatedQr:
    fields: dict[str, Any] = {
        "amount": amount,
        "description": description,
        "fee_by": settings.buatqris_fee_by,
        "callback_url": f"{settings.public_base_url.rstrip('/')}/webhooks/buatqris",
    }
    if settings.buatqris_test:
        fields["test"] = 1
    return _call(settings, "api_create_qris", fields, CreatedQr)


def check_status(settings: Settings, transaction_id: str) -> CheckedStatus:
    fields = {"transaction_id": transaction_id}
    return _call(settings, "api_check_status", fields, CheckedStatus)
