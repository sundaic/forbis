from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import (
    Account,
    FeeBy,
    PaymentStatus,
    PayoutStatus,
    ProofDecision,
    RefundFault,
    RefundStatus,
)
from app.models.base import Base, Created, Timestamps, fk, non_negative, one_of


class Payment(Timestamps, Base):
    __tablename__ = "payments"
    __table_args__ = (
        one_of("status", PaymentStatus),
        one_of("fee_by", FeeBy),
        non_negative("amount"),
        Index(
            "uq_payments_pending_order",
            "order_id",
            unique=True,
            sqlite_where=text("status = 'pending'"),
        ),
        Index(None, "status", "expired_at"),
    )

    order_id: Mapped[int] = mapped_column(fk("orders.id"), index=True)
    transaction_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    amount: Mapped[int]  # order total we send
    total_amount: Mapped[int | None]  # what the buyer pays, from the provider
    amount_uniq: Mapped[int | None]
    admin_fee: Mapped[int | None]
    credit_amount: Mapped[int | None]  # what reaches our BuatQris balance
    fee_by: Mapped[str] = mapped_column(String(10))
    qr_url: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(10), default=PaymentStatus.PENDING)
    source: Mapped[str | None] = mapped_column(String(10))  # webhook / check / manual
    manual_ref: Mapped[str | None] = mapped_column(String(100), unique=True)
    expired_at: Mapped[datetime]
    paid_at: Mapped[datetime | None]
    last_checked_at: Mapped[datetime | None]
    needs_refund: Mapped[bool] = mapped_column(default=False)


class WebhookEvent(Created, Base):
    __tablename__ = "webhook_events"

    body_sha256: Mapped[str] = mapped_column(String(64), index=True)
    transaction_id: Mapped[str | None] = mapped_column(String(64))
    amount: Mapped[int | None]
    is_test: Mapped[bool | None]
    outcome: Mapped[str] = mapped_column(String(30))
    payment_id: Mapped[int | None] = mapped_column(fk("payments.id"))
    handled_by: Mapped[int | None] = mapped_column(fk("users.id"))
    handled_at: Mapped[datetime | None]


class PaymentProof(Created, Base):
    __tablename__ = "payment_proofs"
    __table_args__ = (one_of("decision", ProofDecision),)

    payment_id: Mapped[int] = mapped_column(fk("payments.id"), index=True)
    file_id: Mapped[int] = mapped_column(fk("files.id"))
    note: Mapped[str | None] = mapped_column(String(300))
    reviewed_by: Mapped[int | None] = mapped_column(fk("users.id"))
    decision: Mapped[str | None] = mapped_column(String(10))


class LedgerEntry(Created, Base):
    """Append-only; triggers in the migration reject UPDATE and DELETE."""

    __tablename__ = "ledger_entries"
    __table_args__ = (
        one_of("account", Account),
        UniqueConstraint("event_key", "account"),
        Index(None, "account", "business_id"),
    )

    account: Mapped[str] = mapped_column(String(10))
    business_id: Mapped[int | None] = mapped_column(fk("businesses.id"))
    order_id: Mapped[int | None] = mapped_column(fk("orders.id"))
    event_key: Mapped[str] = mapped_column(String(120))
    amount: Mapped[int]  # signed
    note: Mapped[str | None] = mapped_column(String(300))


class Payout(Timestamps, Base):
    __tablename__ = "payouts"
    __table_args__ = (
        one_of("status", PayoutStatus),
        non_negative("amount"),
        non_negative("bank_fee"),
        Index(
            "uq_payouts_open_business",
            "business_id",
            unique=True,
            sqlite_where=text("status = 'diproses'"),
        ),
    )

    business_id: Mapped[int] = mapped_column(fk("businesses.id"))
    amount: Mapped[int]
    bank_fee: Mapped[int]
    bank_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(10), default=PayoutStatus.DIPROSES)
    proof_file_id: Mapped[int | None] = mapped_column(fk("files.id"))
    failure_reason: Mapped[str | None] = mapped_column(String(300))
    admin_id: Mapped[int] = mapped_column(fk("users.id"))


class Refund(Timestamps, Base):
    __tablename__ = "refunds"
    __table_args__ = (
        one_of("status", RefundStatus),
        one_of("fault", RefundFault),
        non_negative("amount"),
        non_negative("bank_fee"),
    )

    order_id: Mapped[int] = mapped_column(fk("orders.id"), index=True)
    payment_id: Mapped[int] = mapped_column(fk("payments.id"), unique=True)
    amount: Mapped[int]
    bank_fee: Mapped[int] = mapped_column(default=0)
    fault: Mapped[str] = mapped_column(String(10))
    destination: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default=RefundStatus.MENUNGGU_DATA)
    proof_file_id: Mapped[int | None] = mapped_column(fk("files.id"))
    admin_id: Mapped[int | None] = mapped_column(fk("users.id"))


class Disbursement(Created, Base):
    __tablename__ = "disbursements"
    __table_args__ = (non_negative("amount"), non_negative("bank_fee"))

    recipient: Mapped[str] = mapped_column(String(150))
    amount: Mapped[int]
    bank_fee: Mapped[int]
    note: Mapped[str | None] = mapped_column(String(300))
    proof_file_id: Mapped[int] = mapped_column(fk("files.id"))
    # Bank details blacked out; this is the only copy the public ever sees.
    public_proof_file_id: Mapped[int] = mapped_column(fk("files.id"))
    admin_id: Mapped[int] = mapped_column(fk("users.id"))


class Reconciliation(Created, Base):
    __tablename__ = "reconciliations"

    admin_id: Mapped[int] = mapped_column(fk("users.id"))
    buatqris_balance: Mapped[int]
    bank_balance: Mapped[int]
    in_transit: Mapped[int]
    expected: Mapped[int]
    difference: Mapped[int]
    note: Mapped[str | None] = mapped_column(String(300))
