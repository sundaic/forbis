"""Deadline alerts. Each situation is raised once, even after an admin acknowledges it."""

from datetime import timedelta

from sqlalchemy import Engine, exists, select
from sqlalchemy.orm import Session

from app.core.audit import alert
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import DisputeStatus, TicketStatus
from app.core.time import WIB, now_utc
from app.jobs import Job
from app.models import AdminAlert, Business, Dispute, DisputeMessage, Order, Ticket

NEAR_DUE = timedelta(hours=24)
SELLER_REPLY_WINDOW = timedelta(hours=72)


def _alert_once(session: Session, settings: Settings, key: str, message: str) -> None:
    if session.scalar(select(AdminAlert.id).where(AdminAlert.key == key).limit(1)) is None:
        alert(session, settings, key, message)


def alert_ticket_deadlines(engine: Engine, settings: Settings) -> None:
    now = now_utc()
    with write_session(engine) as session:
        for ticket in session.scalars(
            select(Ticket).where(Ticket.status != TicketStatus.SELESAI).order_by(Ticket.id)
        ):
            # Until the first reply the earlier of the two deadlines is the one that matters.
            due = ticket.resolution_due_at
            if ticket.first_responded_at is None:
                due = min(due, ticket.first_response_due_at)
            if due - now > NEAR_DUE:
                continue
            stage, label = ("late", "melewati") if due < now else ("near", "mendekati")
            _alert_once(
                session,
                settings,
                f"ticket_due:{ticket.id}:{stage}:{due:%Y%m%d}",
                f"Tiket #{ticket.id} ({ticket.kind}) {label} tenggat "
                f"{due.astimezone(WIB):%d-%m-%Y %H:%M} WIB",
            )


def alert_unanswered_disputes(engine: Engine, settings: Settings) -> None:
    with write_session(engine) as session:
        dispute_ids = session.scalars(
            select(Dispute.id)
            .join(Order, Order.id == Dispute.order_id)
            .join(Business, Business.id == Order.business_id)
            .where(
                Dispute.status == DisputeStatus.TERBUKA,
                Dispute.created_at <= now_utc() - SELLER_REPLY_WINDOW,
                # A complaint opened by the seller already states the seller's side.
                Dispute.opened_by.is_distinct_from(Business.owner_id),
                ~exists().where(
                    DisputeMessage.dispute_id == Dispute.id,
                    DisputeMessage.author_id == Business.owner_id,
                ),
            )
            .order_by(Dispute.id)
        ).all()
        for dispute_id in dispute_ids:
            _alert_once(
                session,
                settings,
                f"dispute_no_reply:{dispute_id}",
                f"Komplain #{dispute_id} belum ditanggapi penjual selama 3 hari",
            )


JOBS: list[Job] = [
    Job("ticket_deadlines", 3600, alert_ticket_deadlines),
    Job("unanswered_disputes", 86_400, alert_unanswered_disputes),
]
