from typing import Annotated

from pydantic import BeforeValidator, Field, StringConstraints

from app.core.enums import Account, PayoutStatus, RefundFault, RefundStatus
from app.core.schemas import Input, Name, Output, Reason
from app.core.time import WibDateTime

MAX_MONEY = 1_000_000_000_000
Positive = Annotated[int, Field(strict=True, ge=1, le=MAX_MONEY)]
NonNegative = Annotated[int, Field(strict=True, ge=0, le=MAX_MONEY)]
Signed = Annotated[int, Field(strict=True, ge=-MAX_MONEY, le=MAX_MONEY)]
Note = Annotated[str, StringConstraints(max_length=300)]
ShortReason = Annotated[str, StringConstraints(min_length=3, max_length=300)]
BankName = Annotated[str, StringConstraints(min_length=2, max_length=60)]
AccountNumber = Annotated[
    str,
    BeforeValidator(lambda v: v.replace(" ", "").replace("-", "") if isinstance(v, str) else v),
    StringConstraints(pattern=r"^[0-9]{5,40}$"),
]
Reference = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9._/-]{3,100}$")]


class DestinationIn(Input):
    bank_name: BankName
    account_number: AccountNumber
    account_holder: Name


class RefundSentIn(Input):
    bank_fee: NonNegative
    proof_file_id: int


class OrderRefundIn(Input):
    reason: Reason
    fault: RefundFault


class PayoutIn(Input):
    business_id: int
    amount: Positive
    bank_fee: NonNegative


class ProofIn(Input):
    proof_file_id: int


class ReasonIn(Input):
    reason: ShortReason


class DisbursementIn(Input):
    recipient: Annotated[str, StringConstraints(min_length=2, max_length=150)]
    amount: Positive
    bank_fee: NonNegative
    proof_file_id: int
    public_proof_file_id: int  # the same proof with bank details blacked out
    note: Note | None = None


class ReconciliationIn(Input):
    buatqris_balance: NonNegative
    bank_balance: NonNegative
    in_transit: NonNegative
    note: Note | None = None


class AdjustmentIn(Input):
    account: Account
    business_id: int | None = None
    amount: Signed
    reference: Reference
    note: ShortReason


class Destination(Output):
    bank_name: str
    account_number: str
    account_holder: str


class PartyRefundOut(Output):
    """What an order party sees; destination and proof are for the buyer only."""

    id: int
    order_id: int
    amount: int
    fault: RefundFault
    status: RefundStatus
    destination: Destination | None
    proof_file_id: int | None
    created_at: WibDateTime
    updated_at: WibDateTime


class RefundOut(PartyRefundOut):
    payment_id: int
    bank_fee: int
    admin_id: int | None


class BankSnapshot(Output):
    bank_name: str
    bank_account: str
    bank_holder: str


class PayoutOut(Output):
    id: int
    business_id: int
    amount: int
    bank_fee: int
    bank_snapshot: BankSnapshot
    status: PayoutStatus
    proof_file_id: int | None
    failure_reason: str | None
    created_at: WibDateTime
    updated_at: WibDateTime


class PendingPayout(Output):
    id: int
    amount: int
    bank_fee: int
    created_at: WibDateTime


class HoldInfo(Output):
    manual: bool
    manual_reason: str | None
    until: WibDateTime | None
    open_dispute: bool


class BalanceOut(Output):
    balance: int
    pending_payout: PendingPayout | None
    hold: HoldInfo
    qris_fee_estimate_bps: int
    payout_bank_fee_estimate: int


class SellerEntryOut(Output):
    id: int
    kind: str
    amount: int
    order_id: int | None
    note: str | None
    created_at: WibDateTime
    # Breakdown of the order behind a sale entry.
    order_total: int | None = None
    received: int | None = None
    infaq: int | None = None


class LedgerEntryOut(Output):
    id: int
    account: Account
    amount: int
    business_id: int | None
    order_id: int | None
    event_key: str
    note: str | None
    created_at: WibDateTime


class EligibleOut(Output):
    business_id: int
    name: str | None
    balance: int
    bank_name: str
    bank_account: str
    bank_holder: str
    holder_mismatch: bool  # account name differs from the identity card (U4)
    bank_fee_estimate: int


class DisbursementOut(Output):
    id: int
    recipient: str
    amount: int
    bank_fee: int
    note: str | None
    proof_file_id: int
    public_proof_file_id: int
    admin_id: int
    created_at: WibDateTime


class PublicDisbursement(Output):
    id: int
    recipient: str
    amount: int
    note: str | None
    created_at: WibDateTime
    proof_url: str


class InfaqOut(Output):
    collected: int
    disbursed: int
    balance: int
    disbursements: list[PublicDisbursement]
    disbursement_count: int


class ReconciliationOut(Output):
    id: int
    admin_id: int
    buatqris_balance: int
    bank_balance: int
    in_transit: int
    expected: int
    difference: int
    note: str | None
    created_at: WibDateTime


class HoldOut(Output):
    business_id: int
    manual_hold_at: WibDateTime | None
    manual_hold_reason: str | None
    payout_hold_until: WibDateTime | None
