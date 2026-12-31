"""Money rules behind the finance endpoints. Entries are written by `ledger.service` only."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import CursorResult, func, select, update
from sqlalchemy.orm import Session

from app.core.enums import Account, DisputeStatus, PayoutStatus
from app.core.errors import AppError, conflict, not_found
from app.core.time import now_utc
from app.ledger import service as ledger
from app.models import Business, Dispute, Order, Payout, Reconciliation, Refund

RECONCILIATION_MAX_AGE = timedelta(hours=24)


def move(session: Session, record: Payout | Refund, source: str, **values: Any) -> None:
    """Conditional status change: of two concurrent requests only one wins."""
    model = type(record)
    result = session.execute(
        update(model)
        .where(model.id == record.id, model.status == source)
        .values(**values)
        .execution_options(synchronize_session=False)
    )
    assert isinstance(result, CursorResult)  # noqa: S101 - narrows the type for mypy
    if result.rowcount != 1:
        raise conflict("Data sudah berubah, muat ulang halaman")
    session.refresh(record)


def has_open_dispute(session: Session, business_id: int) -> bool:
    statement = (
        select(Dispute.id)
        .join(Order, Order.id == Dispute.order_id)
        .where(Order.business_id == business_id, Dispute.status == DisputeStatus.TERBUKA)
        .limit(1)
    )
    return session.scalar(statement) is not None


def auto_hold_until(business: Business) -> datetime | None:
    until = business.payout_hold_until
    return until if until is not None and until > now_utc() else None


def in_process_payout(session: Session, business_id: int) -> Payout | None:
    return session.scalar(
        select(Payout).where(
            Payout.business_id == business_id, Payout.status == PayoutStatus.DIPROSES
        )
    )


def expected_funds(session: Session) -> int:
    """What BuatQris + bank + transfers in transit should add up to."""
    in_process = session.scalar(
        select(func.coalesce(func.sum(Payout.amount + Payout.bank_fee), 0)).where(
            Payout.status == PayoutStatus.DIPROSES
        )
    )
    return ledger.total(session) + (in_process or 0)


def _require_reconciled(session: Session) -> None:
    # Only the newest result counts: a later mismatch blocks payouts until it is explained.
    latest = session.scalar(
        select(Reconciliation)
        .order_by(Reconciliation.created_at.desc(), Reconciliation.id.desc())
        .limit(1)
    )
    if (
        latest is None
        or latest.difference != 0
        or latest.created_at < now_utc() - RECONCILIATION_MAX_AGE
    ):
        raise conflict(
            "Lakukan rekonsiliasi dengan selisih nol dalam 24 jam terakhir",
            "RECONCILIATION_REQUIRED",
        )


def create_payout(
    session: Session, business_id: int, amount: int, bank_fee: int, admin_id: int
) -> Payout:
    """Must run inside a write transaction, which serialises the balance check."""
    business = session.get(Business, business_id)
    if business is None:
        raise not_found("Usaha tidak ditemukan")
    _require_reconciled(session)
    if business.manual_hold_at is not None or auto_hold_until(business) is not None:
        raise AppError(409, "PAYOUT_HELD", "Pencairan usaha ini sedang ditahan")
    if has_open_dispute(session, business_id):
        raise AppError(409, "PAYOUT_HELD", "Pencairan ditahan karena ada komplain terbuka")
    if in_process_payout(session, business_id) is not None:
        raise conflict("Masih ada pencairan yang sedang diproses untuk usaha ini")
    if amount + bank_fee > ledger.balance(session, Account.PENJUAL, business_id):
        raise conflict("Saldo tidak cukup untuk jumlah pencairan dan biaya transfer")
    if not (business.bank_name and business.bank_account and business.bank_holder):
        raise conflict("Rekening usaha belum lengkap")
    record = Payout(
        business_id=business_id,
        amount=amount,
        bank_fee=bank_fee,
        bank_snapshot={
            "bank_name": business.bank_name,
            "bank_account": business.bank_account,
            "bank_holder": business.bank_holder,
        },
        admin_id=admin_id,
    )
    session.add(record)
    session.flush()
    ledger.payout(session, record)
    return record
