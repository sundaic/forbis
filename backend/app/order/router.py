from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from app.core.audit import audit
from app.core.auth import AnyAdmin, CurrentUser, Principal, Verifier, business_of
from app.core.deps import ClientIp, Db, SettingsDep, Write
from app.core.enums import BusinessStatus, OrderStatus
from app.core.errors import conflict
from app.core.schemas import Envelope, Page, PageQuery, Period, paginate
from app.models import Business, Order, OrderItem
from app.order import service, state
from app.order.schemas import (
    AcceptOffer,
    Offer,
    OrderCreate,
    OrderDetail,
    OrderId,
    OrderSummary,
    OrderUpdate,
    ReasonBody,
    Ship,
)

router = APIRouter(prefix="/api/v1", tags=["order"])

Paging = Annotated[PageQuery, Depends()]
# Sellers keep their history after suspension or closure.
READ_SALES = (BusinessStatus.AKTIF, BusinessStatus.DITANGGUHKAN, BusinessStatus.BERAKHIR)
# Running orders are still served while suspended; new offers are not.
SERVE_SALES = (BusinessStatus.AKTIF, BusinessStatus.DITANGGUHKAN)


class OrderFilter:
    def __init__(
        self,
        period: Annotated[Period, Depends()],
        status: OrderStatus | None = None,
        q: Annotated[str | None, Query(max_length=100)] = None,
    ) -> None:
        self.period, self.status, self.q = period, status, q

    def apply(self, statement: Select[Any]) -> Select[Any]:
        if self.status is not None:
            statement = statement.where(Order.status == self.status)
        if self.q:
            matches = select(OrderItem.order_id).where(
                OrderItem.name.icontains(self.q, autoescape=True)
            )
            number = int(self.q) if self.q.isdecimal() and len(self.q) < 10 else 0
            statement = statement.where(or_(Order.id == number, Order.id.in_(matches)))
        return self.period.apply(statement, Order.created_at)


Filters = Annotated[OrderFilter, Depends()]


def _page(
    session: Session,
    statement: Select[Any],
    filters: OrderFilter,
    paging: PageQuery,
) -> Page[OrderSummary]:
    statement = filters.apply(statement)
    rows, meta = paginate(
        session, statement.order_by(Order.created_at.desc(), Order.id.desc()), paging
    )
    return Page(data=service.summaries(session, rows), meta=meta)


def _sale(
    session: Session, user: Principal, order_id: int, *statuses: BusinessStatus
) -> tuple[Business, Order]:
    business = business_of(session, user.user_id, *statuses)
    return business, service.sale_order(session, order_id, business.id)


@router.post("/orders", status_code=201)
def create(body: OrderCreate, user: CurrentUser, session: Write) -> Envelope[OrderDetail]:
    order = service.create_order(session, user.user_id, body)
    return Envelope(data=service.detail(session, order))


@router.get("/orders")
def list_orders(
    user: CurrentUser, session: Db, paging: Paging, filters: Filters
) -> Page[OrderSummary]:
    statement = select(Order).where(Order.buyer_id == user.user_id)
    return _page(session, statement, filters, paging)


@router.get("/orders/{order_id}")
def get_order(order_id: OrderId, user: CurrentUser, session: Db) -> Envelope[OrderDetail]:
    order = service.buyer_order(session, order_id, user.user_id)
    return Envelope(data=service.detail(session, order))


@router.patch("/orders/{order_id}")
def update_order(
    order_id: OrderId, body: OrderUpdate, user: CurrentUser, session: Write
) -> Envelope[OrderDetail]:
    order = service.buyer_order(session, order_id, user.user_id)
    return Envelope(data=service.detail(session, service.update_address(session, order, body)))


@router.post("/orders/{order_id}/accept")
def accept_offer(
    order_id: OrderId, body: AcceptOffer, user: CurrentUser, session: Write
) -> Envelope[OrderDetail]:
    order = service.buyer_order(session, order_id, user.user_id)
    service.accept_offer(session, order, body.offer_version)
    return Envelope(data=service.detail(session, order))


@router.post("/orders/{order_id}/extend")
def extend_deadline(order_id: OrderId, user: CurrentUser, session: Write) -> Envelope[OrderDetail]:
    order = service.buyer_order(session, order_id, user.user_id)
    return Envelope(data=service.detail(session, service.extend_deadline(session, order)))


@router.post("/orders/{order_id}/complete")
def complete(order_id: OrderId, user: CurrentUser, session: Write) -> Envelope[OrderDetail]:
    order = service.buyer_order(session, order_id, user.user_id)
    service.complete(session, order, user.user_id)
    return Envelope(data=service.detail(session, order))


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: OrderId, user: CurrentUser, session: Write) -> Envelope[OrderDetail]:
    order = service.buyer_order(session, order_id, user.user_id)
    service.cancel(session, order, user.user_id, None, by_buyer=True)
    return Envelope(data=service.detail(session, order))


@router.post("/orders/{order_id}/dispute")
def open_buyer_dispute(
    order_id: OrderId,
    body: ReasonBody,
    user: CurrentUser,
    session: Write,
    settings: SettingsDep,
) -> Envelope[OrderDetail]:
    order = service.buyer_order(session, order_id, user.user_id)
    service.dispute(session, settings, order, user.user_id, body.reason, by_buyer=True)
    return Envelope(data=service.detail(session, order))


@router.get("/me/sales")
def list_sales(
    user: CurrentUser, session: Db, paging: Paging, filters: Filters
) -> Page[OrderSummary]:
    business = business_of(session, user.user_id, *READ_SALES)
    statement = select(Order).where(Order.business_id == business.id)
    return _page(session, statement, filters, paging)


@router.get("/me/sales/{order_id}")
def get_sale(
    order_id: OrderId, user: CurrentUser, session: Db, settings: SettingsDep
) -> Envelope[OrderDetail]:
    _, order = _sale(session, user, order_id, *READ_SALES)
    return Envelope(data=service.detail(session, order, seller_settings=settings))


@router.post("/me/sales/{order_id}/offer")
def offer(
    order_id: OrderId, body: Offer, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[OrderDetail]:
    _, order = _sale(session, user, order_id, BusinessStatus.AKTIF)
    service.make_offer(session, order, body, user.user_id)
    return Envelope(data=service.detail(session, order, seller_settings=settings))


@router.post("/me/sales/{order_id}/ship")
def ship(
    order_id: OrderId, body: Ship, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[OrderDetail]:
    _, order = _sale(session, user, order_id, *SERVE_SALES)
    service.ship(session, order, user.user_id, body.tracking_note)
    return Envelope(data=service.detail(session, order, seller_settings=settings))


@router.post("/me/sales/{order_id}/cancel")
def cancel_sale(
    order_id: OrderId, body: ReasonBody, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[OrderDetail]:
    _, order = _sale(session, user, order_id, *SERVE_SALES)
    service.cancel(session, order, user.user_id, body.reason, by_buyer=False)
    return Envelope(data=service.detail(session, order, seller_settings=settings))


@router.post("/me/sales/{order_id}/dispute")
def dispute_sale(
    order_id: OrderId, body: ReasonBody, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[OrderDetail]:
    _, order = _sale(session, user, order_id, *SERVE_SALES)
    service.dispute(session, settings, order, user.user_id, body.reason, by_buyer=False)
    return Envelope(data=service.detail(session, order, seller_settings=settings))


@router.get("/admin/orders")
def admin_list(
    admin: AnyAdmin,
    session: Db,
    paging: Paging,
    filters: Filters,
    business: int | None = None,
    buyer: int | None = None,
) -> Page[OrderSummary]:
    statement = select(Order)
    if business is not None:
        statement = statement.where(Order.business_id == business)
    if buyer is not None:
        statement = statement.where(Order.buyer_id == buyer)
    return _page(session, statement, filters, paging)


@router.get("/admin/orders/{order_id}")
def admin_get(order_id: OrderId, admin: AnyAdmin, session: Db) -> Envelope[OrderDetail]:
    return Envelope(data=service.detail(session, service.any_order(session, order_id)))


@router.post("/admin/orders/{order_id}/complete")
def admin_complete(
    order_id: OrderId, body: ReasonBody, admin: Verifier, session: Write, ip: ClientIp
) -> Envelope[OrderDetail]:
    order = service.any_order(session, order_id)
    if not service.already_applied(session, order, OrderStatus.SELESAI, admin.user_id):
        if order.status != OrderStatus.DIKIRIM:
            raise conflict("Hanya pesanan yang sudah dikirim yang bisa diselesaikan")
        state.complete_order(session, order, actor_id=admin.user_id, reason=body.reason)
        audit(session, admin.user_id, "order.complete", f"order:{order.id}", body.model_dump(), ip)
        service.notify(
            session,
            order,
            "Pesanan diselesaikan admin",
            f"diselesaikan oleh admin. Alasan: {body.reason}",
            buyer=True,
            seller=True,
        )
    return Envelope(data=service.detail(session, order))


@router.post("/admin/orders/{order_id}/cancel")
def admin_cancel(
    order_id: OrderId, body: ReasonBody, admin: Verifier, session: Write, ip: ClientIp
) -> Envelope[OrderDetail]:
    order = service.any_order(session, order_id)
    if not service.already_applied(session, order, OrderStatus.BATAL, admin.user_id):
        # The state machine only allows `batal` before payment.
        state.transition(
            session, order, OrderStatus.BATAL, actor_id=admin.user_id, reason=body.reason
        )
        audit(session, admin.user_id, "order.cancel", f"order:{order.id}", body.model_dump(), ip)
        service.notify(
            session,
            order,
            "Pesanan dibatalkan admin",
            f"dibatalkan oleh admin. Alasan: {body.reason}",
            buyer=True,
            seller=True,
        )
    return Envelope(data=service.detail(session, order))
