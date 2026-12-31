"""The only place that writes ledger entries (see docs/pembayaran.md).

Every function needs a write transaction and is idempotent through `event_key`.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import Account, RefundFault
from app.models import Disbursement, LedgerEntry, Order, Payment, Payout, Refund

Line = tuple[Account, int]


def post(
    session: Session,
    event_key: str,
    lines: list[Line],
    *,
    business_id: int | None = None,
    order_id: int | None = None,
    note: str | None = None,
) -> bool:
    """Returns False when the event was already recorded."""
    if session.scalar(select(LedgerEntry.id).where(LedgerEntry.event_key == event_key).limit(1)):
        return False
    for account, amount in lines:
        if amount:
            session.add(
                LedgerEntry(
                    account=account,
                    amount=amount,
                    event_key=event_key,
                    # Only the seller account is tracked per business.
                    business_id=business_id,
                    order_id=order_id,
                    note=note,
                )
            )
    session.flush()
    return True


def balance(session: Session, account: Account, business_id: int | None = None) -> int:
    statement = select(func.coalesce(func.sum(LedgerEntry.amount), 0)).where(
        LedgerEntry.account == account
    )
    if business_id is not None:
        statement = statement.where(LedgerEntry.business_id == business_id)
    return session.scalar(statement) or 0


def total(session: Session) -> int:
    return session.scalar(select(func.coalesce(func.sum(LedgerEntry.amount), 0))) or 0


def _credit(payment: Payment) -> int:
    if payment.credit_amount is None:
        raise RuntimeError(f"payment {payment.id} has no credit_amount")
    return payment.credit_amount


def record_paid(session: Session, payment: Payment, business_id: int) -> None:
    """Every successful payment, duplicates and cancelled orders included."""
    post(
        session,
        f"paid:{payment.id}",
        [(Account.TITIPAN, _credit(payment))],
        business_id=business_id,
        order_id=payment.order_id,
    )


def _completion(session: Session, order: Order) -> tuple[int, int]:
    if order.paid_payment_id is None:
        raise RuntimeError(f"order {order.id} has no paid payment")
    payment = session.get_one(Payment, order.paid_payment_id)
    return _credit(payment), order.infaq_amount


def complete(session: Session, order: Order) -> None:
    credit, infaq = _completion(session, order)
    post(
        session,
        f"complete:{order.id}",
        [(Account.TITIPAN, -credit), (Account.PENJUAL, credit - infaq), (Account.INFAQ, infaq)],
        business_id=order.business_id,
        order_id=order.id,
    )


def uncomplete(session: Session, order: Order) -> None:
    """Reverses `complete` before refunding a finished order."""
    credit, infaq = _completion(session, order)
    post(
        session,
        f"uncomplete:{order.id}",
        [(Account.TITIPAN, credit), (Account.PENJUAL, infaq - credit), (Account.INFAQ, -infaq)],
        business_id=order.business_id,
        order_id=order.id,
    )


def open_refund(session: Session, payment: Payment, fault: RefundFault) -> Refund:
    """One refund per payment, for everything the buyer paid."""
    existing = session.scalar(select(Refund).where(Refund.payment_id == payment.id))
    if existing is not None:
        return existing
    refund = Refund(
        order_id=payment.order_id,
        payment_id=payment.id,
        amount=payment.total_amount or payment.amount,
        fault=fault,
    )
    payment.needs_refund = True
    session.add(refund)
    session.flush()
    return refund


def refund_sent(session: Session, refund: Refund, business_id: int) -> None:
    credit = _credit(session.get_one(Payment, refund.payment_id))
    # Whatever leaves beyond what we received (unique code, transfer fee) is borne by the party
    # at fault.
    shortfall = refund.amount + refund.bank_fee - credit
    bearer = Account.PENJUAL if refund.fault == RefundFault.SELLER else Account.PLATFORM
    post(
        session,
        f"refund:{refund.id}",
        [(Account.TITIPAN, -credit), (bearer, -shortfall)],
        business_id=business_id,
        order_id=refund.order_id,
    )


def payout(session: Session, record: Payout) -> None:
    post(
        session,
        f"payout:{record.id}",
        [(Account.PENJUAL, -(record.amount + record.bank_fee))],
        business_id=record.business_id,
    )


def payout_reversal(session: Session, record: Payout) -> None:
    post(
        session,
        f"payout_reversal:{record.id}",
        [(Account.PENJUAL, record.amount + record.bank_fee)],
        business_id=record.business_id,
    )


def disbursement(session: Session, record: Disbursement) -> None:
    post(
        session,
        f"disb:{record.id}",
        [(Account.INFAQ, -record.amount), (Account.PLATFORM, -record.bank_fee)],
        note=record.recipient,
    )


def adjustment(
    session: Session,
    reference: str,
    account: Account,
    amount: int,
    note: str,
    business_id: int | None = None,
) -> bool:
    return post(
        session, f"adj:{reference}", [(account, amount)], business_id=business_id, note=note
    )
