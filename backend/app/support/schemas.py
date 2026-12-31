from datetime import date
from typing import Annotated, Any, Literal

from pydantic import Field, StrictBool, StrictInt, StringConstraints

from app.core.enums import (
    DisputeStatus,
    OrderStatus,
    RefundFault,
    ReportStatus,
    ReportTarget,
    Resolution,
    TicketKind,
    TicketStatus,
)
from app.core.schemas import Input, Output, Reason
from app.core.time import WibDateTime

Message = Annotated[str, StringConstraints(min_length=1, max_length=4000)]
Note = Annotated[str, StringConstraints(max_length=500)]
RowId = Annotated[int, Field(ge=1, le=2**53)]
DisputeAuthor = Literal["pembeli", "penjual", "admin"]
TicketAuthor = Literal["pengguna", "admin"]


# Disputes


class MessageIn(Input):
    body: Message
    file_id: RowId | None = None


class DisputeOut(Output):
    id: int
    order_id: int
    opened_by_role: Literal["pembeli", "penjual", "sistem", "admin"]
    reason: str
    status: DisputeStatus
    resolution: Resolution | None
    created_at: WibDateTime
    resolved_at: WibDateTime | None


class DisputeMessageOut(Output):
    id: int
    author_role: DisputeAuthor
    mine: bool
    body: str
    file_id: int | None
    created_at: WibDateTime


class AdminDisputeOut(DisputeOut):
    order_status: OrderStatus
    business_id: int
    business_name: str | None
    seller_replied: bool


class DisputeItemOut(Output):
    name: str
    price: int
    qty: int


class AdminDisputeDetail(AdminDisputeOut):
    buyer_id: int
    buyer_name: str
    status_before: OrderStatus
    delivery_method: str
    subtotal: int
    shipping_cost: int
    paid_amount: int | None
    tracking_note: str | None
    items: list[DisputeItemOut]
    messages: list[DisputeMessageOut]


class DecideIn(Input):
    resolution: Resolution
    fault: Literal[RefundFault.SELLER, RefundFault.PLATFORM] | None = None
    reason: Reason


# Reports


class ReportIn(Input):
    target_type: ReportTarget
    target_id: RowId
    reason: Reason


class ReportOut(Output):
    id: int
    target_type: ReportTarget
    target_id: int
    reason: str
    status: ReportStatus
    created_at: WibDateTime


class AdminReportOut(ReportOut):
    reporter_id: int
    target_label: str | None
    note: str | None
    updated_at: WibDateTime


class ReportPatch(Input):
    status: ReportStatus
    note: Note | None = None


# Tickets


class TicketIn(Input):
    kind: TicketKind
    subject: Annotated[str, StringConstraints(min_length=3, max_length=150)]
    message: Message
    file_id: RowId | None = None


class TicketOut(Output):
    id: int
    kind: TicketKind
    subject: str
    status: TicketStatus
    first_response_due_at: WibDateTime
    resolution_due_at: WibDateTime
    first_responded_at: WibDateTime | None
    created_at: WibDateTime
    updated_at: WibDateTime


class TicketMessageOut(Output):
    id: int
    author_role: TicketAuthor
    body: str
    file_id: int | None
    created_at: WibDateTime


class TicketDetail(TicketOut):
    messages: list[TicketMessageOut]


class AdminTicketOut(TicketOut):
    user_id: int
    user_name: str
    overdue: bool


class AdminTicketDetail(AdminTicketOut):
    messages: list[TicketMessageOut]


class TicketPatch(Input):
    status: Literal[TicketStatus.DIPROSES, TicketStatus.MENUNGGU_PENGGUNA, TicketStatus.SELESAI]
    note: Note | None = None


# Data export (only the caller's own data)


class ExportProfile(Output):
    id: int
    name: str
    email: str
    phone: str | None
    role: str
    address: str | None
    city: str | None
    postal_code: str | None
    email_verified_at: WibDateTime | None
    created_at: WibDateTime


class ExportConsent(Output):
    document: str
    version: str
    ip: str
    created_at: WibDateTime


class ExportOrder(Output):
    id: int
    business_id: int
    status: OrderStatus
    delivery_method: str
    subtotal: int
    shipping_cost: int
    recipient_name: str
    recipient_phone: str
    address: str | None
    note: str | None
    created_at: WibDateTime
    items: list[DisputeItemOut]


class ExportIdentity(Output):
    legal_name: str | None
    nik_masked: str | None
    birth_place: str | None
    birth_date: date | None
    address: str | None


class ExportBusiness(Output):
    id: int
    status: str
    name: str | None
    description: str | None
    city: str | None
    service_area: str | None
    open_hours: str | None
    whatsapp: str | None
    pesantren: str | None
    batch_year: int | None
    bank_name: str | None
    bank_account: str | None
    bank_holder: str | None
    nib: str | None
    halal_cert_no: str | None
    created_at: WibDateTime
    identity: ExportIdentity | None = None


class DataExport(Output):
    profile: ExportProfile
    consents: list[ExportConsent]
    orders: list[ExportOrder]
    business: ExportBusiness | None
    tickets: list[TicketDetail]


# Admin


class AlertOut(Output):
    id: int
    key: str
    severity: str
    message: str
    acknowledged_at: WibDateTime | None
    created_at: WibDateTime


class DashboardOut(Output):
    """A null count means the queue is not visible to the caller's role."""

    alerts_open: int
    businesses_review: int | None = None
    businesses_countersign: int | None = None
    disputes_open: int | None = None
    reports_new: int | None = None
    tickets_open: int | None = None
    tickets_overdue: int | None = None
    payment_proofs_pending: int | None = None
    refunds_open: int | None = None
    payouts_processing: int | None = None


class AuditOut(Output):
    id: int
    actor_id: int | None
    action: str
    target: str
    detail: dict[str, Any] | None
    ip: str | None
    created_at: WibDateTime


Hours = Annotated[StrictInt, Field(ge=1, le=720)]
FeeBps = Annotated[StrictInt, Field(ge=0, le=1000)]
BankFee = Annotated[StrictInt, Field(ge=0, le=100_000)]
Amount = Annotated[StrictInt, Field(ge=1, le=100_000_000)]
OpenOrders = Annotated[StrictInt, Field(ge=1, le=100)]
AppVersion = Annotated[str, StringConstraints(pattern=r"^$|^\d{1,4}(\.\d{1,4}){0,2}$")]
Holidays = Annotated[list[date], Field(max_length=200)]


class OrderDeadlineHours(Input):
    diajukan: Hours
    ditawarkan: Hours
    menunggu_bayar: Hours


class SettingsOut(Output):
    order_deadline_hours: OrderDeadlineHours
    qris_fee_estimate_bps: int
    payout_bank_fee_estimate: int
    min_order_amount: int
    max_order_amount: int
    max_open_orders_per_buyer: int
    payments_enabled: bool
    maintenance_mode: bool
    min_app_version: str
    holidays: list[date]


class SettingsPatch(Input):
    """Every key of app_settings.DEFAULTS, all optional; an explicit null fails its type."""

    order_deadline_hours: OrderDeadlineHours = None  # type: ignore[assignment]
    qris_fee_estimate_bps: FeeBps = None  # type: ignore[assignment]
    payout_bank_fee_estimate: BankFee = None  # type: ignore[assignment]
    min_order_amount: Amount = None  # type: ignore[assignment]
    max_order_amount: Amount = None  # type: ignore[assignment]
    max_open_orders_per_buyer: OpenOrders = None  # type: ignore[assignment]
    payments_enabled: StrictBool = None  # type: ignore[assignment]
    maintenance_mode: StrictBool = None  # type: ignore[assignment]
    min_app_version: AppVersion = None  # type: ignore[assignment]
    holidays: Holidays = None  # type: ignore[assignment]
