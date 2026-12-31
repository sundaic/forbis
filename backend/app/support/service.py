"""Queries and rules shared by the user and admin routes of this module."""

from datetime import datetime, timedelta

from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.orm import Session

from app.core import app_settings, files
from app.core.auth import Principal
from app.core.enums import FileKind, Role, TicketKind, TicketStatus
from app.core.errors import forbidden, not_found
from app.core.time import add_working_days_wib
from app.models import Business, Dispute, DisputeMessage, Order, Ticket, TicketMessage
from app.support.schemas import (
    DisputeAuthor,
    DisputeMessageOut,
    DisputeOut,
    TicketMessageOut,
)

PERSONAL_DATA_HOURS = 72
OBJECTION_WORKING_DAYS = 14
COMPLAINT_RESPONSE_WORKING_DAYS = 2
COMPLAINT_RESOLUTION_WORKING_DAYS = 14


def due_dates(session: Session, kind: str, now: datetime) -> tuple[datetime, datetime]:
    """(first response, resolution) deadlines, see docs/kasus.md A12, U16 and the terms."""
    if kind == TicketKind.DATA_PRIBADI:
        due = now + timedelta(hours=PERSONAL_DATA_HOURS)
        return due, due
    holidays = set(app_settings.get(session, "holidays"))
    if kind == TicketKind.KEBERATAN:
        due = add_working_days_wib(now, OBJECTION_WORKING_DAYS, holidays)
        return due, due
    return (
        add_working_days_wib(now, COMPLAINT_RESPONSE_WORKING_DAYS, holidays),
        add_working_days_wib(now, COMPLAINT_RESOLUTION_WORKING_DAYS, holidays),
    )


def overdue_clause(now: datetime) -> ColumnElement[bool]:
    return and_(
        Ticket.status != TicketStatus.SELESAI,
        or_(
            Ticket.resolution_due_at < now,
            and_(Ticket.first_responded_at.is_(None), Ticket.first_response_due_at < now),
        ),
    )


def is_overdue(ticket: Ticket, now: datetime) -> bool:
    return ticket.status != TicketStatus.SELESAI and (
        ticket.resolution_due_at < now
        or (ticket.first_responded_at is None and ticket.first_response_due_at < now)
    )


def add_ticket_message(
    session: Session, ticket: Ticket, author_id: int, body: str, file_id: int | None
) -> TicketMessage:
    if file_id is not None:
        files.require_own_file(session, file_id, author_id, FileKind.LAMPIRAN)
    message = TicketMessage(ticket_id=ticket.id, author_id=author_id, body=body, file_id=file_id)
    session.add(message)
    session.flush()
    return message


def ticket_message_out(ticket: Ticket, message: TicketMessage) -> TicketMessageOut:
    return TicketMessageOut(
        id=message.id,
        author_role="pengguna" if message.author_id == ticket.user_id else "admin",
        body=message.body,
        file_id=message.file_id,
        created_at=message.created_at,
    )


def ticket_messages(session: Session, ticket: Ticket) -> list[TicketMessageOut]:
    rows = session.scalars(
        select(TicketMessage)
        .where(TicketMessage.ticket_id == ticket.id)
        .order_by(TicketMessage.created_at, TicketMessage.id)
    )
    return [ticket_message_out(ticket, row) for row in rows]


def order_for_party(session: Session, order_id: int, user: Principal) -> Order:
    """The order, for its buyer, its seller or a verifier. Anyone else gets 404."""
    order = session.get(Order, order_id)
    if order is None:
        raise not_found()
    if order.buyer_id == user.user_id or _owner_id(session, order) == user.user_id:
        return order
    if not user.is_admin:
        raise not_found()
    if user.role not in (Role.VERIFIKATOR, Role.SUPERADMIN):
        raise forbidden()
    return order


def _owner_id(session: Session, order: Order) -> int:
    return session.get_one(Business, order.business_id).owner_id


def latest_dispute(session: Session, order_id: int) -> Dispute:
    dispute = session.scalar(
        select(Dispute).where(Dispute.order_id == order_id).order_by(Dispute.id.desc()).limit(1)
    )
    if dispute is None:
        raise not_found("Pesanan ini tidak memiliki komplain")
    return dispute


def _author_role(order: Order, owner_id: int, author_id: int) -> DisputeAuthor:
    if author_id == order.buyer_id:
        return "pembeli"
    return "penjual" if author_id == owner_id else "admin"


def dispute_out(session: Session, order: Order, dispute: Dispute) -> DisputeOut:
    opener = dispute.opened_by
    return DisputeOut(
        id=dispute.id,
        order_id=dispute.order_id,
        opened_by_role="sistem"
        if opener is None
        else _author_role(order, _owner_id(session, order), opener),
        reason=dispute.reason,
        status=dispute.status,
        resolution=dispute.resolution,
        created_at=dispute.created_at,
        resolved_at=dispute.resolved_at,
    )


def dispute_message_out(
    session: Session, order: Order, messages: list[DisputeMessage], viewer_id: int
) -> list[DisputeMessageOut]:
    owner_id = _owner_id(session, order)
    return [
        DisputeMessageOut(
            id=message.id,
            author_role=_author_role(order, owner_id, message.author_id),
            mine=message.author_id == viewer_id,
            body=message.body,
            file_id=message.file_id,
            created_at=message.created_at,
        )
        for message in messages
    ]
