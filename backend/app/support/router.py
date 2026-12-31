from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import files
from app.core.audit import audit
from app.core.auth import CurrentUser
from app.core.db import write_session
from app.core.deps import ClientIp, Db, EngineDep, SettingsDep
from app.core.enums import (
    BusinessStatus,
    DisputeStatus,
    FileKind,
    ProductStatus,
    ReportStatus,
    ReportTarget,
    TicketKind,
    TicketStatus,
)
from app.core.errors import conflict, not_found
from app.core.ratelimit import hit
from app.core.schemas import Envelope, Page, PageQuery, paginate
from app.core.time import now_utc
from app.models import Business, DisputeMessage, Product, Report, Ticket, User
from app.support import admin_router, export, service
from app.support.schemas import (
    DataExport,
    DisputeMessageOut,
    DisputeOut,
    MessageIn,
    ReportIn,
    ReportOut,
    TicketDetail,
    TicketIn,
    TicketMessageOut,
    TicketOut,
)

DAY_SECONDS = 86_400
TICKETS_PER_DAY = 5
REPORTS_PER_DAY = 10
MESSAGES_PER_DAY = 20
REPORTABLE_BUSINESS = (
    BusinessStatus.AKTIF,
    BusinessStatus.DITANGGUHKAN,
    BusinessStatus.BERAKHIR,
)

router = APIRouter(prefix="/api/v1", tags=["support"])
router.include_router(admin_router.router)

Paging = Annotated[PageQuery, Depends()]


@router.get("/orders/{order_id}/dispute")
def get_dispute(order_id: int, user: CurrentUser, session: Db) -> Envelope[DisputeOut]:
    order = service.order_for_party(session, order_id, user)
    dispute = service.latest_dispute(session, order.id)
    return Envelope(data=service.dispute_out(session, order, dispute))


@router.get("/orders/{order_id}/dispute/messages")
def list_dispute_messages(
    order_id: int, user: CurrentUser, session: Db, query: Paging
) -> Page[DisputeMessageOut]:
    order = service.order_for_party(session, order_id, user)
    dispute = service.latest_dispute(session, order.id)
    rows, meta = paginate(
        session,
        select(DisputeMessage)
        .where(DisputeMessage.dispute_id == dispute.id)
        .order_by(DisputeMessage.created_at, DisputeMessage.id),
        query,
    )
    return Page(data=service.dispute_message_out(session, order, rows, user.user_id), meta=meta)


@router.post("/orders/{order_id}/dispute/messages", status_code=201)
def post_dispute_message(
    order_id: int,
    body: MessageIn,
    user: CurrentUser,
    engine: EngineDep,
    ip: ClientIp,
) -> Envelope[DisputeMessageOut]:
    hit(engine, f"dispute_message:{user.user_id}", MESSAGES_PER_DAY, DAY_SECONDS)
    with write_session(engine) as session:
        order = service.order_for_party(session, order_id, user)
        dispute = service.latest_dispute(session, order.id)
        if dispute.status != DisputeStatus.TERBUKA:
            raise conflict("Komplain ini sudah selesai")
        if body.file_id is not None:
            files.require_own_file(session, body.file_id, user.user_id, FileKind.LAMPIRAN)
        message = DisputeMessage(
            dispute_id=dispute.id, author_id=user.user_id, body=body.body, file_id=body.file_id
        )
        session.add(message)
        session.flush()
        if user.is_admin:
            audit(session, user.user_id, "dispute.message", f"dispute:{dispute.id}", ip=ip)
        [result] = service.dispute_message_out(session, order, [message], user.user_id)
    return Envelope(data=result)


def _target_exists(session: Session, target_type: ReportTarget, target_id: int) -> bool:
    """Only things the reporter could have seen."""
    if target_type == ReportTarget.PRODUCT:
        product = session.get(Product, target_id)
        return (
            product is not None
            and product.deleted_at is None
            and product.status != ProductStatus.DRAF
        )
    if target_type == ReportTarget.BUSINESS:
        business = session.get(Business, target_id)
        return business is not None and business.status in REPORTABLE_BUSINESS
    return session.get(User, target_id) is not None


@router.post("/reports", status_code=201)
def create_report(
    body: ReportIn, user: CurrentUser, engine: EngineDep, response: Response
) -> Envelope[ReportOut]:
    hit(engine, f"report:{user.user_id}", REPORTS_PER_DAY, DAY_SECONDS)
    with write_session(engine) as session:
        if not _target_exists(session, body.target_type, body.target_id):
            raise not_found()
        report = session.scalar(
            select(Report)
            .where(
                Report.reporter_id == user.user_id,
                Report.target_type == body.target_type,
                Report.target_id == body.target_id,
                Report.status == ReportStatus.BARU,
            )
            .limit(1)
        )
        if report is not None:
            response.status_code = 200
        else:
            report = Report(reporter_id=user.user_id, **body.model_dump())
            session.add(report)
            session.flush()
    return Envelope(data=ReportOut.model_validate(report))


def _own_ticket(session: Session, ticket_id: int, user_id: int) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None or ticket.user_id != user_id:
        raise not_found()
    return ticket


@router.get("/tickets")
def list_tickets(
    user: CurrentUser,
    session: Db,
    query: Paging,
    status: TicketStatus | None = None,
    kind: TicketKind | None = None,
) -> Page[TicketOut]:
    statement = select(Ticket).where(Ticket.user_id == user.user_id)
    if status:
        statement = statement.where(Ticket.status == status)
    if kind:
        statement = statement.where(Ticket.kind == kind)
    rows, meta = paginate(
        session, statement.order_by(Ticket.created_at.desc(), Ticket.id.desc()), query
    )
    return Page(data=[TicketOut.model_validate(row) for row in rows], meta=meta)


@router.post("/tickets", status_code=201)
def create_ticket(body: TicketIn, user: CurrentUser, engine: EngineDep) -> Envelope[TicketDetail]:
    hit(engine, f"ticket:{user.user_id}", TICKETS_PER_DAY, DAY_SECONDS)
    with write_session(engine) as session:
        now = now_utc()
        first_response_due, resolution_due = service.due_dates(session, body.kind, now)
        ticket = Ticket(
            user_id=user.user_id,
            kind=body.kind,
            subject=body.subject,
            first_response_due_at=first_response_due,
            resolution_due_at=resolution_due,
            created_at=now,
            updated_at=now,
        )
        session.add(ticket)
        session.flush()
        service.add_ticket_message(session, ticket, user.user_id, body.message, body.file_id)
        result = TicketDetail(
            **TicketOut.model_validate(ticket).model_dump(),
            messages=service.ticket_messages(session, ticket),
        )
    return Envelope(data=result)


@router.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, user: CurrentUser, session: Db) -> Envelope[TicketDetail]:
    ticket = _own_ticket(session, ticket_id, user.user_id)
    return Envelope(
        data=TicketDetail(
            **TicketOut.model_validate(ticket).model_dump(),
            messages=service.ticket_messages(session, ticket),
        )
    )


@router.post("/tickets/{ticket_id}/messages", status_code=201)
def post_ticket_message(
    ticket_id: int, body: MessageIn, user: CurrentUser, engine: EngineDep
) -> Envelope[TicketMessageOut]:
    hit(engine, f"ticket_message:{user.user_id}", MESSAGES_PER_DAY, DAY_SECONDS)
    with write_session(engine) as session:
        ticket = _own_ticket(session, ticket_id, user.user_id)
        if ticket.status == TicketStatus.SELESAI:
            raise conflict("Tiket sudah selesai, buat tiket baru")
        message = service.add_ticket_message(session, ticket, user.user_id, body.body, body.file_id)
        if ticket.status == TicketStatus.MENUNGGU_PENGGUNA:
            ticket.status = TicketStatus.DIPROSES
        ticket.updated_at = now_utc()
        result = service.ticket_message_out(ticket, message)
    return Envelope(data=result)


@router.get("/me/data-export")
def export_my_data(user: CurrentUser, session: Db, settings: SettingsDep) -> Envelope[DataExport]:
    return Envelope(data=export.build(session, settings, user.user_id))
