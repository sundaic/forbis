"""Deadlines: auto-cancel unpaid orders, auto-complete shipped ones, remind, and flag stalls."""

from datetime import timedelta

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.core.audit import alert
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import OrderStatus as S
from app.core.time import WIB, now_utc
from app.jobs import Job
from app.models import AdminAlert, Order, OrderEvent
from app.order import service, state
from app.payment import service as payment_service

UNSHIPPED_AFTER = timedelta(days=7)
REMIND_BEFORE = timedelta(hours=24)
# The payment window is itself about a day, so a day's notice would fire immediately.
REMIND_BEFORE_PAYMENT = timedelta(hours=6)
REMINDERS = {
    S.DIAJUKAN: (False, "segera kirim penawaran"),
    S.DITAWARKAN: (True, "setujui penawaran penjual"),
    S.MENUNGGU_BAYAR: (True, "selesaikan pembayaran"),
    S.DIKIRIM: (True, "konfirmasi penerimaan atau ajukan komplain"),
}


def _overdue(engine: Engine, statuses: frozenset[S]) -> list[tuple[int, str]]:
    with Session(engine) as session:
        rows = session.execute(
            select(Order.id, Order.status)
            .where(Order.status.in_(statuses), Order.deadline_at < now_utc())
            .order_by(Order.id)
        )
        return [(row.id, row.status) for row in rows]


def _still_overdue(session: Session, order_id: int, status: str) -> Order | None:
    order = session.get_one(Order, order_id)
    if order.status != status or order.deadline_at is None or order.deadline_at >= now_utc():
        return None
    return order


def cancel_expired(engine: Engine, settings: Settings) -> None:
    for order_id, status in _overdue(engine, state.UNPAID):
        # Outside any write transaction: it calls the payment provider.
        if status == S.MENUNGGU_BAYAR and not payment_service.refresh_pending(
            engine, settings, order_id
        ):
            continue
        with write_session(engine) as session:
            order = _still_overdue(session, order_id, status)
            if order is None:
                continue
            state.transition(session, order, S.BATAL, actor_id=None, reason="Melewati batas waktu")
            service.notify(
                session,
                order,
                "Pesanan dibatalkan otomatis",
                "dibatalkan karena melewati batas waktu.",
                buyer=True,
                seller=True,
            )


def complete_shipped(engine: Engine, settings: Settings) -> None:
    for order_id, status in _overdue(engine, frozenset({S.DIKIRIM})):
        with write_session(engine) as session:
            order = _still_overdue(session, order_id, status)
            if order is None:
                continue
            state.complete_order(session, order, actor_id=None, reason="Selesai otomatis")
            service.notify(
                session,
                order,
                "Pesanan selesai otomatis",
                "diselesaikan otomatis karena batas konfirmasi terlewati.",
                buyer=True,
                seller=True,
            )


def remind(engine: Engine, settings: Settings) -> None:
    now = now_utc()
    with write_session(engine) as session:
        orders = session.scalars(
            select(Order)
            .where(
                Order.status.in_(REMINDERS),
                Order.reminded_at.is_(None),
                Order.deadline_at > now,
                Order.deadline_at <= now + REMIND_BEFORE,
            )
            .order_by(Order.id)
        ).all()
        for order in orders:
            status = S(order.status)
            assert order.deadline_at is not None  # noqa: S101 - filtered above, narrows for mypy
            if status == S.MENUNGGU_BAYAR and order.deadline_at > now + REMIND_BEFORE_PAYMENT:
                continue
            to_buyer, action = REMINDERS[status]
            deadline = order.deadline_at.astimezone(WIB).strftime("%d-%m-%Y %H:%M WIB")
            service.notify(
                session,
                order,
                "Pengingat batas waktu",
                f"{action} sebelum {deadline}.",
                buyer=to_buyer,
                seller=not to_buyer,
            )
            order.reminded_at = now


def flag_unshipped(engine: Engine, settings: Settings) -> None:
    paid_at = (
        select(func.max(OrderEvent.created_at))
        .where(OrderEvent.order_id == Order.id, OrderEvent.to_status == S.DIBAYAR)
        .scalar_subquery()
    )
    with write_session(engine) as session:
        order_ids = session.scalars(
            select(Order.id)
            .where(Order.status == S.DIBAYAR, paid_at < now_utc() - UNSHIPPED_AFTER)
            .order_by(Order.id)
        ).all()
        for order_id in order_ids:
            key = f"order_unshipped:{order_id}"
            # Raised once per order, even after the admin acknowledged it.
            if session.scalar(select(AdminAlert.id).where(AdminAlert.key == key).limit(1)):
                continue
            alert(
                session,
                settings,
                key,
                f"Pesanan #{order_id} sudah dibayar lebih dari 7 hari tetapi belum dikirim",
            )


JOBS: list[Job] = [
    Job("order_cancel_expired", 60, cancel_expired),
    Job("order_complete_shipped", 300, complete_shipped),
    Job("order_remind", 600, remind),
    Job("order_flag_unshipped", 3600, flag_unshipped),
]
