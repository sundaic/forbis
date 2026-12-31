from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

from app.core.schemas import Input, Output, Reason
from app.core.time import WibDateTime


class PaymentOut(Output):
    id: int
    order_id: int
    transaction_id: str | None
    status: str
    amount: int
    total_amount: int | None
    amount_uniq: int | None
    admin_fee: int | None
    fee_by: str
    qr_url: str | None  # null while the QR is still being created
    expired_at: WibDateTime
    paid_at: WibDateTime | None
    needs_refund: bool
    created_at: WibDateTime


class AdminPaymentOut(PaymentOut):
    credit_amount: int | None
    source: str | None
    manual_ref: str | None
    last_checked_at: WibDateTime | None


class ProofIn(Input):
    file_id: int = Field(ge=1)
    note: str | None = Field(None, max_length=300)


class ProofOut(Output):
    id: int
    payment_id: int
    file_id: int
    note: str | None
    decision: str | None
    reviewed_by: int | None
    created_at: WibDateTime


class RejectIn(Input):
    reason: Reason


class ConfirmManualIn(Input):
    manual_ref: str = Field(min_length=3, max_length=100)
    amount_received: int = Field(gt=0, le=100_000_000)
    proof_file_id: int = Field(ge=1)


class WebhookEventOut(Output):
    id: int
    transaction_id: str | None
    amount: int | None
    is_test: bool | None
    outcome: str
    payment_id: int | None
    handled_by: int | None
    handled_at: WibDateTime | None
    created_at: WibDateTime


class WebhookPayload(BaseModel):
    """What BuatQris sends; unknown fields are ignored."""

    event: Literal["payment.success", "payment.expired", "payment.failed"]
    transaction_id: str = Field(min_length=1, max_length=64)
    status: Literal["success", "expired", "failed"]
    amount: int = Field(ge=0, le=1_000_000_000)
    total_amount: int | None = Field(None, gt=0, le=1_000_000_000)
    credit_amount: int | None = Field(None, ge=0, le=1_000_000_000)
    admin_fee: int | None = Field(None, ge=0, le=1_000_000_000)
    is_test: bool
    paid_at: AwareDatetime | None = None
