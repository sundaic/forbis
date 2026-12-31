"""Order rules shared by the HTTP routes and the jobs. All writes need a write transaction."""

from collections.abc import Sequence
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import app_settings, mail, rules
from app.core.audit import alert
from app.core.config import Settings
from app.core.constants import (
    AUTO_COMPLETE_HOURS_COURIER,
    AUTO_COMPLETE_HOURS_OTHER,
    INFAQ_RATE_BPS,
)
from app.core.enums import DeliveryMethod, FeeBy, PaymentStatus, ProductStatus, Role
from app.core.enums import OrderStatus as S
from app.core.errors import conflict, forbidden, invalid, not_found
from app.core.time import now_utc
from app.models import (
    Business,
    Dispute,
    Order,
    OrderEvent,
    OrderItem,
    Payment,
    Product,
    User,
)
from app.order import state
from app.order.schemas import (
    DisputeOut,
    EventOut,
    ItemOut,
    Offer,
    OrderCreate,
    OrderDetail,
    OrderSummary,
    OrderUpdate,
)


def notify(
    session: Session,
    order: Order,
    subject: str,
    text: str,
    *,
    buyer: bool = False,
    seller: bool = False,
) -> None:
    user_ids = []
    if buyer:
        user_ids.append(order.buyer_id)
    if seller:
        user_ids.append(session.get_one(Business, order.business_id).owner_id)
    for user_id in user_ids:
        mail.enqueue(
            session,
            session.get_one(User, user_id).email,
            "order",
            f"[Forbis] {subject} - pesanan #{order.id}",
            f"Pesanan #{order.id}: {text}",
        )


def buyer_order(session: Session, order_id: int, buyer_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None or order.buyer_id != buyer_id:
        raise not_found("Pesanan tidak ditemukan")
    return order


def sale_order(session: Session, order_id: int, business_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None or order.business_id != business_id:
        raise not_found("Pesanan tidak ditemukan")
    return order


def any_order(session: Session, order_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None:
        raise not_found("Pesanan tidak ditemukan")
    return order


def already_applied(session: Session, order: Order, to: S, actor_id: int) -> bool:
    """A retry: the order is already in `to` and this actor put it there."""
    if order.status != to:
        return False
    last_actor = session.scalar(
        select(OrderEvent.actor_id)
        .where(OrderEvent.order_id == order.id, OrderEvent.to_status == to)
        .order_by(OrderEvent.id.desc())
        .limit(1)
    )
    return last_actor == actor_id


def _require_address(delivery_method: str, address: str | None) -> None:
    if delivery_method == DeliveryMethod.KURIR and not address:
        raise invalid("address", "Alamat wajib diisi untuk pengiriman kurir")


def create_order(session: Session, buyer_id: int, data: OrderCreate) -> Order:
    existing = session.scalar(
        select(Order).where(Order.buyer_id == buyer_id, Order.client_key == data.client_key)
    )
    if existing is not None:
        return existing
    if session.get_one(User, buyer_id).role != Role.USER:
        raise forbidden("Akun admin tidak bisa memesan")
    _require_address(data.delivery_method, data.address)

    wanted = {item.product_id: item.qty for item in data.items}
    if len(wanted) != len(data.items):
        raise invalid("items", "Produk yang sama tidak boleh ditulis dua kali")
    products = {
        product.id: product
        for product in session.scalars(select(Product).where(Product.id.in_(wanted)))
    }
    if len(products) != len(wanted) or any(
        p.status != ProductStatus.AKTIF or p.deleted_at or p.taken_down_at
        for p in products.values()
    ):
        raise not_found("Produk tidak ditemukan")
    if len({product.business_id for product in products.values()}) != 1:
        raise invalid("items", "Satu pesanan hanya untuk satu usaha")
    business = session.get_one(Business, next(iter(products.values())).business_id)
    if business.owner_id == buyer_id:
        raise conflict("Anda tidak bisa memesan dari usaha sendiri")
    block = rules.order_block(session, business)
    if block is not None:
        code, message = block
        raise conflict(message, code)
    if not all(product.available for product in products.values()):
        raise conflict("Produk sedang habis")

    limit = app_settings.get(session, "max_open_orders_per_buyer")
    open_count = session.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.buyer_id == buyer_id, Order.status == S.DIAJUKAN)
    )
    if (open_count or 0) >= limit:
        raise conflict(f"Maksimal {limit} pesanan yang menunggu penawaran")

    subtotal = sum(products[pid].price * qty for pid, qty in wanted.items())
    order = Order(
        buyer_id=buyer_id,
        business_id=business.id,
        client_key=data.client_key,
        delivery_method=data.delivery_method,
        subtotal=subtotal,
        infaq_rate_bps=INFAQ_RATE_BPS,
        infaq_amount=subtotal * INFAQ_RATE_BPS // 10_000,
        recipient_name=data.recipient_name,
        recipient_phone=data.recipient_phone,
        address=data.address,
        note=data.note,
        deadline_at=state.deadline_for(session, S.DIAJUKAN, data.delivery_method),
    )
    session.add(order)
    session.flush()
    session.add_all(
        OrderItem(
            order_id=order.id,
            product_id=pid,
            name=products[pid].name,
            price=products[pid].price,
            qty=qty,
        )
        for pid, qty in wanted.items()
    )
    state.record_event(session, order.id, None, S.DIAJUKAN, buyer_id)
    notify(session, order, "Pesanan baru", "ada pesanan baru, segera kirim penawaran.", seller=True)
    return order


def update_address(session: Session, order: Order, data: OrderUpdate) -> Order:
    changes = data.model_dump(exclude_unset=True)
    if all(getattr(order, field) == value for field, value in changes.items()):
        return order
    if order.status != S.DIAJUKAN:
        raise conflict("Alamat hanya bisa diubah sebelum penjual mengirim penawaran")
    for field in ("recipient_name", "recipient_phone"):
        if field in changes and changes[field] is None:
            raise invalid(field, "Tidak boleh kosong")
    _require_address(order.delivery_method, changes.get("address", order.address))
    for field, value in changes.items():
        setattr(order, field, value)
    notify(session, order, "Data penerima diubah", "pembeli mengubah data penerima.", seller=True)
    return order


def _offer_note(session: Session, order_id: int) -> str | None:
    return session.scalar(
        select(OrderEvent.reason)
        .where(OrderEvent.order_id == order_id, OrderEvent.to_status == S.DITAWARKAN)
        .order_by(OrderEvent.id.desc())
        .limit(1)
    )


def make_offer(session: Session, order: Order, data: Offer, actor_id: int) -> Order:
    items = session.scalars(select(OrderItem).where(OrderItem.order_id == order.id)).all()
    prices = {item.id: item.price for item in data.items}
    if len(prices) != len(data.items) or prices.keys() != {item.id for item in items}:
        raise invalid("items", "Isi harga untuk setiap barang pada pesanan, masing-masing sekali")
    if order.delivery_method != DeliveryMethod.KURIR and data.shipping_cost:
        raise invalid("shipping_cost", "Ongkir harus 0 untuk ambil sendiri atau jasa")
    if (
        order.status == S.DITAWARKAN
        and order.shipping_cost == data.shipping_cost
        and all(item.price == prices[item.id] for item in items)
        and _offer_note(session, order.id) == data.note
    ):
        return order

    subtotal = sum(prices[item.id] * item.qty for item in items)
    total = subtotal + data.shipping_cost
    low = app_settings.get(session, "min_order_amount")
    high = app_settings.get(session, "max_order_amount")
    if not low <= total <= high:
        raise invalid("items", f"Total pesanan harus Rp {low} sampai Rp {high}")
    state.transition(
        session,
        order,
        S.DITAWARKAN,
        actor_id=actor_id,
        reason=data.note,
        expected_offer_version=order.offer_version,
        offer_version=order.offer_version + 1,
        subtotal=subtotal,
        shipping_cost=data.shipping_cost,
        infaq_amount=subtotal * order.infaq_rate_bps // 10_000,
    )
    for item in items:
        item.price = prices[item.id]
    notify(
        session,
        order,
        "Penawaran harga",
        f"penjual menawarkan total Rp {total}. Buka pesanan untuk menyetujui.",
        buyer=True,
    )
    return order


def accept_offer(session: Session, order: Order, offer_version: int) -> Order:
    if order.offer_version != offer_version:
        raise conflict("Penawaran sudah berubah, muat ulang untuk melihat harga baru")
    # Anything past `ditawarkan` (except a cancellation) means this version was accepted.
    if order.status not in (S.DIAJUKAN, S.DITAWARKAN, S.BATAL):
        return order
    state.transition(
        session,
        order,
        S.MENUNGGU_BAYAR,
        actor_id=order.buyer_id,
        expected_offer_version=offer_version,
    )
    notify(session, order, "Penawaran disetujui", "pembeli menyetujui harga.", seller=True)
    return order


def extend_deadline(session: Session, order: Order) -> Order:
    if order.status != S.DIKIRIM:
        raise conflict("Perpanjangan hanya untuk pesanan yang sudah dikirim")
    if order.extended_at is not None:
        return order
    hours = (
        AUTO_COMPLETE_HOURS_COURIER
        if order.delivery_method == DeliveryMethod.KURIR
        else AUTO_COMPLETE_HOURS_OTHER
    )
    order.deadline_at = (order.deadline_at or now_utc()) + timedelta(hours=hours)
    order.extended_at = now_utc()
    order.reminded_at = None
    state.record_event(
        session, order.id, S.DIKIRIM, S.DIKIRIM, order.buyer_id, "Batas waktu diperpanjang"
    )
    notify(
        session,
        order,
        "Batas waktu diperpanjang",
        "pembeli memperpanjang batas konfirmasi.",
        seller=True,
    )
    return order


def complete(session: Session, order: Order, actor_id: int) -> Order:
    if already_applied(session, order, S.SELESAI, actor_id):
        return order
    # A disputed order is closed by the admin decision, not by the buyer.
    if order.status != S.DIKIRIM:
        raise conflict("Hanya pesanan yang sudah dikirim yang bisa diselesaikan")
    state.complete_order(session, order, actor_id=actor_id)
    notify(session, order, "Pesanan selesai", "pembeli mengonfirmasi pesanan.", seller=True)
    return order


def cancel(
    session: Session, order: Order, actor_id: int, reason: str | None, *, by_buyer: bool
) -> Order:
    if already_applied(session, order, S.BATAL, actor_id):
        return order
    state.transition(session, order, S.BATAL, actor_id=actor_id, reason=reason)
    who = "pembeli" if by_buyer else "penjual"
    notify(
        session,
        order,
        "Pesanan dibatalkan",
        f"dibatalkan oleh {who}." + (f" Alasan: {reason}" if reason else ""),
        buyer=not by_buyer,
        seller=by_buyer,
    )
    return order


def ship(session: Session, order: Order, actor_id: int, tracking_note: str | None) -> Order:
    if already_applied(session, order, S.DIKIRIM, actor_id):
        return order
    # `komplain -> dikirim` is for the admin decision only.
    if order.status != S.DIBAYAR:
        raise conflict("Hanya pesanan yang sudah dibayar yang bisa dikirim")
    state.transition(session, order, S.DIKIRIM, actor_id=actor_id, tracking_note=tracking_note)
    done = {
        DeliveryMethod.KURIR: "sudah dikirim",
        DeliveryMethod.AMBIL: "siap diambil",
        DeliveryMethod.JASA: "selesai dikerjakan",
    }[DeliveryMethod(order.delivery_method)]
    notify(
        session,
        order,
        f"Pesanan {done}",
        f"pesanan Anda {done}." + (f" Catatan: {tracking_note}" if tracking_note else ""),
        buyer=True,
    )
    return order


def dispute(
    session: Session,
    settings: Settings,
    order: Order,
    actor_id: int,
    reason: str,
    *,
    by_buyer: bool,
) -> Order:
    if already_applied(session, order, S.KOMPLAIN, actor_id):
        return order
    record = state.open_dispute(session, order, opened_by=actor_id, reason=reason)
    who = "pembeli" if by_buyer else "penjual"
    notify(
        session,
        order,
        "Komplain diajukan",
        f"{who} mengajukan komplain: {reason}",
        buyer=not by_buyer,
        seller=by_buyer,
    )
    alert(session, settings, f"dispute:{record.id}", f"Komplain baru pada pesanan #{order.id}")
    return order


def summaries(session: Session, orders: Sequence[Order]) -> list[OrderSummary]:
    names: dict[int, str | None] = {
        row.id: row.name
        for row in session.execute(
            select(Business.id, Business.name).where(
                Business.id.in_({order.business_id for order in orders})
            )
        )
    }
    return [OrderSummary(**_summary(order, names[order.business_id])) for order in orders]


def _summary(order: Order, business_name: str | None) -> dict[str, object]:
    return {
        "id": order.id,
        "status": order.status,
        "delivery_method": order.delivery_method,
        "offer_version": order.offer_version,
        "subtotal": order.subtotal,
        "shipping_cost": order.shipping_cost,
        "total": order.subtotal + order.shipping_cost,
        "business_id": order.business_id,
        "business_name": business_name,
        "created_at": order.created_at,
        "deadline_at": order.deadline_at,
    }


def detail(
    session: Session, order: Order, *, seller_settings: Settings | None = None
) -> OrderDetail:
    """Pass `seller_settings` for the seller view, which adds the fee and net estimate."""
    business = session.get_one(Business, order.business_id)
    items = session.scalars(
        select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id)
    ).all()
    events = session.scalars(
        select(OrderEvent).where(OrderEvent.order_id == order.id).order_by(OrderEvent.id)
    ).all()
    latest_dispute = session.scalar(
        select(Dispute).where(Dispute.order_id == order.id).order_by(Dispute.id.desc()).limit(1)
    )
    if order.paid_payment_id is not None:
        payment = session.get(Payment, order.paid_payment_id)
    else:
        payment = session.scalar(
            select(Payment).where(Payment.order_id == order.id).order_by(Payment.id.desc()).limit(1)
        )
    actors = {None: "sistem", order.buyer_id: "pembeli", business.owner_id: "penjual"}

    fee = net = None
    if seller_settings is not None:
        total = order.subtotal + order.shipping_cost
        if (
            payment is not None
            and payment.status == PaymentStatus.SUCCESS
            and payment.credit_amount is not None
        ):
            fee = total - payment.credit_amount
        elif seller_settings.buatqris_fee_by == FeeBy.USER.value:
            fee = total * app_settings.get(session, "qris_fee_estimate_bps") // 10_000
        else:
            fee = 0
        net = total - fee - order.infaq_amount

    return OrderDetail.model_validate(
        {
            **_summary(order, business.name),
            "buyer_id": order.buyer_id,
            "business_slug": business.slug,
            "business_whatsapp": business.whatsapp,
            "infaq_amount": order.infaq_amount,
            "recipient_name": order.recipient_name,
            "recipient_phone": order.recipient_phone,
            "address": order.address,
            "note": order.note,
            "offer_note": _offer_note(session, order.id),
            "tracking_note": order.tracking_note,
            "extended_at": order.extended_at,
            "payment_status": payment.status if payment else None,
            "items": [ItemOut.model_validate(item) for item in items],
            "events": [
                EventOut(
                    from_status=event.from_status,
                    to_status=event.to_status,
                    actor=actors.get(event.actor_id, "admin"),
                    reason=event.reason,
                    created_at=event.created_at,
                )
                for event in events
            ],
            "dispute": DisputeOut.model_validate(latest_dispute) if latest_dispute else None,
            "qris_fee_estimate": fee,
            "net_amount": net,
        }
    )
