"""Admin routes; included by app.support.router, which adds the prefix and tag."""

from datetime import date, datetime, time, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import CursorResult, exists, func, select, update
from sqlalchemy.orm import Session

from app.core import app_settings, mail
from app.core.audit import audit
from app.core.auth import AnyAdmin, SuperAdmin, Verifier
from app.core.deps import ClientIp, Db, Write
from app.core.enums import (
    BusinessStatus,
    DisputeStatus,
    OrderStatus,
    PayoutStatus,
    RefundStatus,
    ReportStatus,
    ReportTarget,
    Resolution,
    Role,
    TicketKind,
    TicketStatus,
)
from app.core.errors import conflict, invalid, not_found
from app.core.schemas import Envelope, Page, PageQuery, paginate
from app.core.time import WIB, now_utc
from app.ledger import service as ledger
from app.models import (
    AdminAlert,
    AuditLog,
    Business,
    Dispute,
    DisputeMessage,
    Order,
    OrderItem,
    Payment,
    PaymentProof,
    Payout,
    Product,
    Refund,
    Report,
    Ticket,
    User,
)
from app.order import state
from app.support import service
from app.support.schemas import (
    AdminDisputeDetail,
    AdminDisputeOut,
    AdminReportOut,
    AdminTicketDetail,
    AdminTicketOut,
    AlertOut,
    AuditOut,
    DashboardOut,
    DecideIn,
    DisputeItemOut,
    MessageIn,
    ReportPatch,
    SettingsOut,
    SettingsPatch,
    TicketMessageOut,
    TicketOut,
    TicketPatch,
)

router = APIRouter()
Paging = Annotated[PageQuery, Depends()]


# Disputes


def _seller_replied(session: Session, dispute_ids: list[int]) -> set[int]:
    return set(
        session.scalars(
            select(Dispute.id)
            .join(Order, Order.id == Dispute.order_id)
            .join(Business, Business.id == Order.business_id)
            .where(
                Dispute.id.in_(dispute_ids),
                exists().where(
                    DisputeMessage.dispute_id == Dispute.id,
                    DisputeMessage.author_id == Business.owner_id,
                ),
            )
        )
    )


def _admin_disputes(session: Session, disputes: list[Dispute]) -> list[AdminDisputeOut]:
    orders = {
        order.id: order
        for order in session.scalars(
            select(Order).where(Order.id.in_([d.order_id for d in disputes]))
        )
    }
    businesses = {
        business.id: business
        for business in session.scalars(
            select(Business).where(Business.id.in_([o.business_id for o in orders.values()]))
        )
    }
    replied = _seller_replied(session, [d.id for d in disputes])
    result = []
    for dispute in disputes:
        order = orders[dispute.order_id]
        result.append(
            AdminDisputeOut(
                **service.dispute_out(session, order, dispute).model_dump(),
                order_status=order.status,
                business_id=order.business_id,
                business_name=businesses[order.business_id].name,
                seller_replied=dispute.id in replied,
            )
        )
    return result


def _dispute_detail(session: Session, dispute: Dispute, viewer_id: int) -> AdminDisputeDetail:
    order = session.get_one(Order, dispute.order_id)
    [summary] = _admin_disputes(session, [dispute])
    payment = session.get(Payment, order.paid_payment_id) if order.paid_payment_id else None
    messages = session.scalars(
        select(DisputeMessage)
        .where(DisputeMessage.dispute_id == dispute.id)
        .order_by(DisputeMessage.created_at, DisputeMessage.id)
    ).all()
    items = session.scalars(
        select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id)
    )
    return AdminDisputeDetail(
        **summary.model_dump(),
        buyer_id=order.buyer_id,
        buyer_name=session.get_one(User, order.buyer_id).name,
        status_before=state.status_before_dispute(session, order.id),
        delivery_method=order.delivery_method,
        subtotal=order.subtotal,
        shipping_cost=order.shipping_cost,
        paid_amount=(payment.total_amount or payment.amount) if payment else None,
        tracking_note=order.tracking_note,
        items=[DisputeItemOut.model_validate(item) for item in items],
        messages=service.dispute_message_out(session, order, list(messages), viewer_id),
    )


def _get_dispute(session: Session, dispute_id: int) -> Dispute:
    dispute = session.get(Dispute, dispute_id)
    if dispute is None:
        raise not_found()
    return dispute


@router.get("/admin/disputes")
def admin_list_disputes(
    admin: Verifier, session: Db, query: Paging, status: DisputeStatus | None = None
) -> Page[AdminDisputeOut]:
    statement = select(Dispute)
    if status:
        statement = statement.where(Dispute.status == status)
    rows, meta = paginate(
        session, statement.order_by(Dispute.created_at.desc(), Dispute.id.desc()), query
    )
    return Page(data=_admin_disputes(session, rows), meta=meta)


@router.get("/admin/disputes/{dispute_id}")
def admin_get_dispute(
    dispute_id: int, admin: Verifier, session: Db
) -> Envelope[AdminDisputeDetail]:
    dispute = _get_dispute(session, dispute_id)
    return Envelope(data=_dispute_detail(session, dispute, admin.user_id))


def _notify_decision(session: Session, order: Order, resolution: Resolution, reason: str) -> None:
    owner_id = session.get_one(Business, order.business_id).owner_id
    if resolution == Resolution.REFUND:
        buyer_text = (
            f"Komplain pesanan #{order.id} disetujui dan dana akan dikembalikan. "
            "Isi rekening tujuan pengembalian di halaman pesanan."
        )
        seller_text = f"Komplain pesanan #{order.id} disetujui: dana dikembalikan ke pembeli."
    else:
        buyer_text = seller_text = f"Komplain pesanan #{order.id} selesai: pesanan dilanjutkan."
    for user_id, text in ((order.buyer_id, buyer_text), (owner_id, seller_text)):
        mail.enqueue(
            session,
            session.get_one(User, user_id).email,
            "dispute_decided",
            f"Keputusan komplain pesanan #{order.id}",
            f"{text}\\n\\nAlasan: {reason}",
        )


@router.post("/admin/disputes/{dispute_id}/decide")
def admin_decide_dispute(
    dispute_id: int, body: DecideIn, admin: Verifier, session: Write, ip: ClientIp
) -> Envelope[AdminDisputeDetail]:
    refund = body.resolution == Resolution.REFUND
    if refund and body.fault is None:
        raise invalid("fault", "Tentukan pihak yang bersalah untuk pengembalian dana")
    if not refund and body.fault is not None:
        raise invalid("fault", "Pihak bersalah hanya untuk pengembalian dana")
    dispute = _get_dispute(session, dispute_id)
    if dispute.status == DisputeStatus.SELESAI:
        if dispute.resolved_by == admin.user_id and dispute.resolution == body.resolution:
            return Envelope(data=_dispute_detail(session, dispute, admin.user_id))
        raise conflict("Komplain sudah diputuskan")
    result = session.execute(
        update(Dispute)
        .where(Dispute.id == dispute.id, Dispute.status == DisputeStatus.TERBUKA)
        .values(
            status=DisputeStatus.SELESAI,
            resolution=body.resolution,
            resolved_by=admin.user_id,
            resolved_at=now_utc(),
        )
    )
    assert isinstance(result, CursorResult)  # noqa: S101 - narrows the type for mypy
    if result.rowcount != 1:
        raise conflict("Komplain sudah diputuskan")
    order = session.get_one(Order, dispute.order_id)
    target = OrderStatus.DIREFUND if refund else state.status_before_dispute(session, order.id)
    state.transition(session, order, target, actor_id=admin.user_id, reason=body.reason)
    if body.fault is not None:
        if order.paid_payment_id is None:
            raise conflict("Pesanan belum dibayar")
        ledger.open_refund(session, session.get_one(Payment, order.paid_payment_id), body.fault)
    _notify_decision(session, order, body.resolution, body.reason)
    audit(
        session,
        admin.user_id,
        "dispute.decide",
        f"dispute:{dispute.id}",
        body.model_dump(mode="json"),
        ip,
    )
    session.refresh(dispute)
    return Envelope(data=_dispute_detail(session, dispute, admin.user_id))


# Reports


def _admin_reports(session: Session, reports: list[Report]) -> list[AdminReportOut]:
    labels: dict[tuple[str, int], str | None] = {}
    for target_type, model in (
        (ReportTarget.PRODUCT, Product),
        (ReportTarget.BUSINESS, Business),
        (ReportTarget.USER, User),
    ):
        ids = [r.target_id for r in reports if r.target_type == target_type]
        if ids:
            for row in session.execute(select(model.id, model.name).where(model.id.in_(ids))):
                labels[target_type, row.id] = row.name
    return [
        AdminReportOut.model_validate(
            {
                **{
                    name: getattr(report, name)
                    for name in AdminReportOut.model_fields
                    if name != "target_label"
                },
                "target_label": labels.get((report.target_type, report.target_id)),
            }
        )
        for report in reports
    ]


@router.get("/admin/reports")
def admin_list_reports(
    admin: Verifier,
    session: Db,
    query: Paging,
    status: ReportStatus | None = None,
    target_type: ReportTarget | None = None,
) -> Page[AdminReportOut]:
    statement = select(Report)
    if status:
        statement = statement.where(Report.status == status)
    if target_type:
        statement = statement.where(Report.target_type == target_type)
    rows, meta = paginate(
        session, statement.order_by(Report.created_at.desc(), Report.id.desc()), query
    )
    return Page(data=_admin_reports(session, rows), meta=meta)


@router.patch("/admin/reports/{report_id}")
def admin_update_report(
    report_id: int, body: ReportPatch, admin: Verifier, session: Write, ip: ClientIp
) -> Envelope[AdminReportOut]:
    report = session.get(Report, report_id)
    if report is None:
        raise not_found()
    if report.status != body.status:
        if report.status != ReportStatus.BARU:
            raise conflict("Laporan sudah ditutup")
        report.status, report.note = body.status, body.note
        session.flush()
        audit(
            session,
            admin.user_id,
            "report.update",
            f"report:{report.id}",
            body.model_dump(mode="json"),
            ip,
        )
    [result] = _admin_reports(session, [report])
    return Envelope(data=result)


# Tickets


def _admin_ticket(ticket: Ticket, user_name: str, now: datetime) -> AdminTicketOut:
    return AdminTicketOut(
        **TicketOut.model_validate(ticket).model_dump(),
        user_id=ticket.user_id,
        user_name=user_name,
        overdue=service.is_overdue(ticket, now),
    )


def _admin_ticket_detail(session: Session, ticket: Ticket) -> AdminTicketDetail:
    name = session.get_one(User, ticket.user_id).name
    return AdminTicketDetail(
        **_admin_ticket(ticket, name, now_utc()).model_dump(),
        messages=service.ticket_messages(session, ticket),
    )


def _get_ticket(session: Session, ticket_id: int) -> Ticket:
    ticket = session.get(Ticket, ticket_id)
    if ticket is None:
        raise not_found()
    return ticket


@router.get("/admin/tickets")
def admin_list_tickets(
    admin: Verifier,
    session: Db,
    query: Paging,
    status: TicketStatus | None = None,
    kind: TicketKind | None = None,
    overdue: bool | None = None,
) -> Page[AdminTicketOut]:
    now = now_utc()
    statement = select(Ticket)
    if status:
        statement = statement.where(Ticket.status == status)
    if kind:
        statement = statement.where(Ticket.kind == kind)
    if overdue is not None:
        clause = service.overdue_clause(now)
        statement = statement.where(clause if overdue else ~clause)
    rows, meta = paginate(
        session, statement.order_by(Ticket.created_at.desc(), Ticket.id.desc()), query
    )
    names = {
        row.id: row.name
        for row in session.execute(
            select(User.id, User.name).where(User.id.in_([t.user_id for t in rows]))
        )
    }
    return Page(data=[_admin_ticket(t, names[t.user_id], now) for t in rows], meta=meta)


@router.get("/admin/tickets/{ticket_id}")
def admin_get_ticket(ticket_id: int, admin: Verifier, session: Db) -> Envelope[AdminTicketDetail]:
    return Envelope(data=_admin_ticket_detail(session, _get_ticket(session, ticket_id)))


@router.post("/admin/tickets/{ticket_id}/messages", status_code=201)
def admin_reply_ticket(
    ticket_id: int, body: MessageIn, admin: Verifier, session: Write, ip: ClientIp
) -> Envelope[TicketMessageOut]:
    ticket = _get_ticket(session, ticket_id)
    if ticket.status == TicketStatus.SELESAI:
        raise conflict("Tiket sudah selesai")
    message = service.add_ticket_message(session, ticket, admin.user_id, body.body, body.file_id)
    now = now_utc()
    ticket.first_responded_at = ticket.first_responded_at or now
    ticket.updated_at = now
    if ticket.status == TicketStatus.BARU:
        ticket.status = TicketStatus.DIPROSES
    mail.enqueue(
        session,
        session.get_one(User, ticket.user_id).email,
        "ticket_reply",
        f"Balasan tiket #{ticket.id}: {ticket.subject}",
        "Tiket Anda sudah dibalas. Buka menu Bantuan untuk membaca balasannya.",
    )
    audit(session, admin.user_id, "ticket.reply", f"ticket:{ticket.id}", ip=ip)
    return Envelope(data=service.ticket_message_out(ticket, message))


@router.patch("/admin/tickets/{ticket_id}")
def admin_update_ticket(
    ticket_id: int, body: TicketPatch, admin: Verifier, session: Write, ip: ClientIp
) -> Envelope[AdminTicketDetail]:
    ticket = _get_ticket(session, ticket_id)
    if ticket.status != body.status:
        if ticket.status == TicketStatus.SELESAI:
            raise conflict("Tiket sudah selesai")
        previous, ticket.status = ticket.status, body.status
        session.flush()
        audit(
            session,
            admin.user_id,
            "ticket.update",
            f"ticket:{ticket.id}",
            {"from": previous, **body.model_dump(mode="json")},
            ip,
        )
    return Envelope(data=_admin_ticket_detail(session, ticket))


# Alerts, dashboard, settings, audit log


@router.get("/admin/alerts")
def admin_list_alerts(
    admin: AnyAdmin, session: Db, query: Paging, acknowledged: bool | None = None
) -> Page[AlertOut]:
    statement = select(AdminAlert)
    if acknowledged is not None:
        column = AdminAlert.acknowledged_at
        statement = statement.where(column.is_not(None) if acknowledged else column.is_(None))
    rows, meta = paginate(
        session, statement.order_by(AdminAlert.created_at.desc(), AdminAlert.id.desc()), query
    )
    return Page(data=[AlertOut.model_validate(row) for row in rows], meta=meta)


@router.post("/admin/alerts/{alert_id}/ack")
def admin_ack_alert(
    alert_id: int, admin: AnyAdmin, session: Write, ip: ClientIp
) -> Envelope[AlertOut]:
    record = session.get(AdminAlert, alert_id)
    if record is None:
        raise not_found()
    if record.acknowledged_at is None:
        record.acknowledged_at = now_utc()
        audit(session, admin.user_id, "alert.ack", f"alert:{record.id}", ip=ip)
    return Envelope(data=AlertOut.model_validate(record))


def _count(session: Session, model: Any, *where: Any) -> int:
    return session.scalar(select(func.count()).select_from(model).where(*where)) or 0


@router.get("/admin/dashboard")
def admin_dashboard(admin: AnyAdmin, session: Db) -> Envelope[DashboardOut]:
    data: dict[str, int] = {
        "alerts_open": _count(session, AdminAlert, AdminAlert.acknowledged_at.is_(None))
    }
    if admin.role in (Role.VERIFIKATOR, Role.SUPERADMIN):
        data["businesses_review"] = _count(
            session, Business, Business.status == BusinessStatus.MENUNGGU_REVIEW
        )
        data["disputes_open"] = _count(session, Dispute, Dispute.status == DisputeStatus.TERBUKA)
        data["reports_new"] = _count(session, Report, Report.status == ReportStatus.BARU)
        data["tickets_open"] = _count(session, Ticket, Ticket.status != TicketStatus.SELESAI)
        data["tickets_overdue"] = _count(session, Ticket, service.overdue_clause(now_utc()))
    if admin.role in (Role.KEUANGAN, Role.SUPERADMIN):
        data["payment_proofs_pending"] = _count(
            session, PaymentProof, PaymentProof.decision.is_(None)
        )
        data["refunds_open"] = _count(session, Refund, Refund.status != RefundStatus.TERKIRIM)
        data["payouts_processing"] = _count(session, Payout, Payout.status == PayoutStatus.DIPROSES)
    if admin.role == Role.SUPERADMIN:
        data["businesses_countersign"] = _count(
            session, Business, Business.status == BusinessStatus.MENUNGGU_TTD
        )
    return Envelope(data=DashboardOut(**data))


def _settings(session: Session) -> SettingsOut:
    return SettingsOut.model_validate(
        {key: app_settings.get(session, key) for key in app_settings.DEFAULTS}
    )


@router.get("/admin/settings")
def admin_get_settings(admin: SuperAdmin, session: Db) -> Envelope[SettingsOut]:
    return Envelope(data=_settings(session))


@router.patch("/admin/settings")
def admin_update_settings(
    body: SettingsPatch, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[SettingsOut]:
    changes = body.model_dump(mode="json", exclude_unset=True)
    if "holidays" in changes:
        changes["holidays"] = sorted(set(changes["holidays"]))
    old = {key: app_settings.get(session, key) for key in app_settings.DEFAULTS}
    new = {**old, **changes}
    if new["min_order_amount"] > new["max_order_amount"]:
        raise invalid("min_order_amount", "Minimum tidak boleh melebihi maksimum")
    changed = {key: [old[key], value] for key, value in changes.items() if old[key] != value}
    for key, (_, value) in changed.items():
        app_settings.put(session, key, value, admin.user_id)
    if changed:
        session.flush()
        audit(session, admin.user_id, "settings.update", "settings", changed, ip)
    return Envelope(data=_settings(session))


def _wib_midnight(day: date) -> datetime:
    return datetime.combine(day, time(), tzinfo=WIB)


@router.get("/admin/audit-logs")
def admin_list_audit_logs(
    admin: SuperAdmin,
    session: Db,
    query: Paging,
    actor_id: int | None = None,
    action: Annotated[str | None, Query(max_length=60)] = None,
    since: Annotated[date | None, Query(alias="from")] = None,
    until: Annotated[date | None, Query(alias="to", lt=date(9999, 1, 1))] = None,
) -> Page[AuditOut]:
    """`from` and `to` are inclusive dates in Jakarta time."""
    statement = select(AuditLog)
    if actor_id is not None:
        statement = statement.where(AuditLog.actor_id == actor_id)
    if action:
        statement = statement.where(AuditLog.action == action)
    if since:
        statement = statement.where(AuditLog.created_at >= _wib_midnight(since))
    if until:
        statement = statement.where(AuditLog.created_at < _wib_midnight(until + timedelta(days=1)))
    rows, meta = paginate(
        session, statement.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()), query
    )
    return Page(data=[AuditOut.model_validate(row) for row in rows], meta=meta)
