"""The order state machine. Nothing else may change `Order.status`."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import CursorResult, select, update
from sqlalchemy.orm import Session

from app.core import app_settings
from app.core.constants import AUTO_COMPLETE_HOURS_COURIER, AUTO_COMPLETE_HOURS_OTHER
from app.core.enums import DeliveryMethod
from app.core.enums import OrderStatus as S
from app.core.errors import conflict
from app.core.time import now_utc
from app.ledger import service as ledger
from app.models import Dispute, Order, OrderEvent

TRANSITIONS: dict[str, frozenset[S]] = {
    S.DIAJUKAN: frozenset({S.DITAWARKAN, S.BATAL}),
    S.DITAWARKAN: frozenset({S.DITAWARKAN, S.MENUNGGU_BAYAR, S.BATAL}),
    S.MENUNGGU_BAYAR: frozenset({S.DIBAYAR, S.BATAL}),
    S.DIBAYAR: frozenset({S.DIKIRIM, S.KOMPLAIN}),
    S.DIKIRIM: frozenset({S.SELESAI, S.KOMPLAIN}),
    S.KOMPLAIN: frozenset({S.SELESAI, S.DIREFUND, S.DIBAYAR, S.DIKIRIM}),
    S.SELESAI: frozenset({S.DIREFUND}),
}
UNPAID = frozenset({S.DIAJUKAN, S.DITAWARKAN, S.MENUNGGU_BAYAR})


def deadline_for(session: Session, status: S, delivery_method: str) -> datetime | None:
    if status == S.DIKIRIM:
        hours = (
            AUTO_COMPLETE_HOURS_COURIER
            if delivery_method == DeliveryMethod.KURIR
            else AUTO_COMPLETE_HOURS_OTHER
        )
    else:
        configured = app_settings.get(session, "order_deadline_hours")
        if status not in configured:
            return None
        hours = configured[status]
    return now_utc() + timedelta(hours=hours)


def record_event(
    session: Session,
    order_id: int,
    from_status: str | None,
    to_status: str,
    actor_id: int | None,
    reason: str | None = None,
) -> None:
    session.add(
        OrderEvent(
            order_id=order_id,
            from_status=from_status,
            to_status=to_status,
            actor_id=actor_id,
            reason=reason,
        )
    )


def transition(
    session: Session,
    order: Order,
    to: S,
    *,
    actor_id: int | None,
    reason: str | None = None,
    expected_offer_version: int | None = None,
    **values: Any,
) -> Order:
    """Conditional update inside a write transaction; a lost race raises 409."""
    source = order.status
    if to not in TRANSITIONS.get(source, frozenset()):
        raise conflict(f"Pesanan berstatus {source} tidak bisa diubah menjadi {to}")
    values.setdefault("deadline_at", deadline_for(session, to, order.delivery_method))
    values.setdefault("reminded_at", None)
    statement = update(Order).where(Order.id == order.id, Order.status == source)
    if expected_offer_version is not None:
        statement = statement.where(Order.offer_version == expected_offer_version)
    result = session.execute(
        statement.values(status=to, **values).execution_options(synchronize_session=False)
    )
    assert isinstance(result, CursorResult)  # noqa: S101 - narrows the type for mypy
    if result.rowcount != 1:
        raise conflict("Pesanan sudah berubah, muat ulang halaman")
    record_event(session, order.id, source, to, actor_id, reason)
    session.flush()
    session.refresh(order)
    return order


def complete_order(
    session: Session, order: Order, *, actor_id: int | None, reason: str | None = None
) -> Order:
    transition(session, order, S.SELESAI, actor_id=actor_id, reason=reason)
    ledger.complete(session, order)
    return order


def open_dispute(session: Session, order: Order, *, opened_by: int | None, reason: str) -> Dispute:
    transition(session, order, S.KOMPLAIN, actor_id=opened_by, reason=reason)
    dispute = Dispute(order_id=order.id, opened_by=opened_by, reason=reason)
    session.add(dispute)
    session.flush()
    return dispute


def status_before_dispute(session: Session, order_id: int) -> S:
    source = session.scalar(
        select(OrderEvent.from_status)
        .where(OrderEvent.order_id == order_id, OrderEvent.to_status == S.KOMPLAIN)
        .order_by(OrderEvent.id.desc())
        .limit(1)
    )
    if source is None:
        raise conflict("Pesanan ini tidak pernah dikomplain")
    return S(source)
