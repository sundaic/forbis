"""Payments. `apply_result` is the only place a payment's outcome takes effect."""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import Engine, select, update
from sqlalchemy.orm import Session

from app.core import mail
from app.core.audit import alert
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import OrderStatus, PaymentStatus, ProofDecision, RefundFault
from app.core.time import now_utc
from app.ledger import service as ledger
from app.models import Business, Order, Payment, PaymentProof, User
from app.order import state
from app.payment import buatqris

log = logging.getLogger("forbis")

CHECK_INTERVAL = timedelta(seconds=20)
PLACEHOLDER_LIFETIME = timedelta(seconds=60)


@dataclass(frozen=True)
class Result:
    status: str
    source: str  # webhook / check / manual
    total_amount: int | None = None
    credit_amount: int | None = None
    admin_fee: int | None = None
    paid_at: datetime | None = None
    # False when an admin received something other than what was billed.
    exact: bool = True


def expire_stale(session: Session, *conditions: object) -> None:
    session.execute(
        update(Payment)
        .where(
            Payment.status == PaymentStatus.PENDING,
            Payment.expired_at <= now_utc(),
            *conditions,  # type: ignore[arg-type]
        )
        .values(status=PaymentStatus.EXPIRED)
    )


def apply_result(session: Session, settings: Settings, payment: Payment, result: Result) -> bool:
    """Needs a write transaction. Returns False when nothing changed.

    Success is final, and is still accepted after expired or failed.
    """
    if payment.status == PaymentStatus.SUCCESS or result.status == PaymentStatus.PENDING:
        return False
    if result.status != PaymentStatus.SUCCESS:
        if payment.status != PaymentStatus.PENDING:
            return False
        payment.status = result.status
        payment.source = result.source
        return True

    payment.status = PaymentStatus.SUCCESS
    payment.source = result.source
    payment.paid_at = result.paid_at or now_utc()
    if result.total_amount is not None:
        payment.total_amount = result.total_amount
    if result.credit_amount is not None:
        payment.credit_amount = result.credit_amount
    if result.admin_fee is not None:
        payment.admin_fee = result.admin_fee
    session.execute(
        update(PaymentProof)
        .where(PaymentProof.payment_id == payment.id, PaymentProof.decision.is_(None))
        .values(decision=ProofDecision.DITERIMA)
    )

    order = session.get_one(Order, payment.order_id)
    business = session.get_one(Business, order.business_id)
    ledger.record_paid(session, payment, order.business_id)
    buyer = session.get_one(User, order.buyer_id)
    if result.exact and order.status == OrderStatus.MENUNGGU_BAYAR:
        state.transition(
            session, order, OrderStatus.DIBAYAR, actor_id=None, paid_payment_id=payment.id
        )
        mail.enqueue(
            session,
            buyer.email,
            "payment_paid",
            f"[Forbis] Pembayaran pesanan #{order.id} diterima",
            f"Pembayaran pesanan #{order.id} sudah kami terima. Penjual akan memprosesnya.",
        )
        seller = session.get_one(User, business.owner_id)
        mail.enqueue(
            session,
            seller.email,
            "payment_paid_seller",
            f"[Forbis] Pesanan #{order.id} sudah dibayar",
            f"Pesanan #{order.id} sudah dibayar pembeli. Silakan diproses.",
        )
    else:
        fault = RefundFault.DUPLICATE if order.paid_payment_id else RefundFault.PLATFORM
        ledger.open_refund(session, payment, fault)
        alert(
            session,
            settings,
            f"payment_refund:{payment.id}",
            f"Pembayaran #{payment.id} (pesanan #{order.id}) tidak bisa dipakai dan perlu "
            "direfund.",
        )
        mail.enqueue(
            session,
            buyer.email,
            "payment_refund",
            f"[Forbis] Dana pesanan #{order.id} akan dikembalikan",
            f"Pembayaran Anda untuk pesanan #{order.id} tidak bisa dipakai untuk pesanan "
            "tersebut. Buka pesanan lalu isi rekening tujuan pengembalian dana.",
        )
    session.flush()
    return True


def check(engine: Engine, settings: Settings, payment_id: int) -> bool:
    """Asks the provider about one payment and applies the answer.

    Returns False without calling when it was asked less than 20 seconds ago. Raises
    `ProviderError` when there is no trustworthy answer.
    """
    now = now_utc()
    with write_session(engine) as session:
        payment = session.get_one(Payment, payment_id)
        transaction_id = payment.transaction_id
        if transaction_id is None or payment.status == PaymentStatus.SUCCESS:
            return True
        previous = payment.last_checked_at
        if previous is not None and now - previous < CHECK_INTERVAL:
            return False
        payment.last_checked_at = now
        amount = payment.amount
    try:
        answer = buatqris.check_status(settings, transaction_id)
        if answer.transaction_id != transaction_id or answer.amount != amount:
            with write_session(engine) as session:
                alert(
                    session,
                    settings,
                    f"check_mismatch:{payment_id}",
                    f"Cek status pembayaran #{payment_id} tidak cocok dengan data kita.",
                )
            raise buatqris.ProviderError("api_check_status: jawaban tidak cocok")
    except buatqris.ProviderError:
        # A failed question does not count, so the next caller really asks again.
        with write_session(engine) as session:
            session.get_one(Payment, payment_id).last_checked_at = previous
        raise
    with write_session(engine) as session:
        apply_result(
            session,
            settings,
            session.get_one(Payment, payment_id),
            Result(
                status=answer.status,
                source="check",
                total_amount=answer.total_amount,
                credit_amount=answer.credit_amount,
                admin_fee=answer.admin_fee,
            ),
        )
    return True


def refresh_pending(engine: Engine, settings: Settings, order_id: int) -> bool:
    """Asks the provider about this order's pending payment and applies the result.

    Returns False when the provider could not be reached (or is being asked right now), so the
    caller must not cancel the order. Returns True when there is nothing pending or the state is
    now up to date.
    """
    with write_session(engine) as session:
        expire_stale(session, Payment.order_id == order_id, Payment.transaction_id.is_(None))
        # A QR we expired on our own clock may still have been paid with the webhook lost.
        payment_ids = session.scalars(
            select(Payment.id)
            .where(
                Payment.order_id == order_id,
                Payment.status.in_((PaymentStatus.PENDING, PaymentStatus.EXPIRED)),
                Payment.transaction_id.is_not(None),
                Payment.expired_at > now_utc() - timedelta(hours=24),
            )
            .order_by(Payment.id)
        ).all()
    up_to_date = True
    for payment_id in payment_ids:
        try:
            up_to_date = check(engine, settings, payment_id) and up_to_date
        except buatqris.ProviderError as error:
            log.warning("payment %s: %s", payment_id, error)
            up_to_date = False
    return up_to_date
