from datetime import datetime

from sqlalchemy import CheckConstraint, Index, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import (
    DeliveryMethod,
    DisputeStatus,
    OrderStatus,
    Resolution,
)
from app.models.base import Base, Created, Timestamps, fk, non_negative, one_of


class Order(Timestamps, Base):
    __tablename__ = "orders"
    __table_args__ = (
        one_of("status", OrderStatus),
        one_of("delivery_method", DeliveryMethod),
        non_negative("subtotal"),
        non_negative("shipping_cost"),
        non_negative("infaq_amount"),
        UniqueConstraint("buyer_id", "client_key"),
        Index(None, "status", "deadline_at"),
    )

    buyer_id: Mapped[int] = mapped_column(fk("users.id"), index=True)
    business_id: Mapped[int] = mapped_column(fk("businesses.id"), index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default=OrderStatus.DIAJUKAN)
    delivery_method: Mapped[str] = mapped_column(String(10))
    offer_version: Mapped[int] = mapped_column(default=0)
    subtotal: Mapped[int] = mapped_column(default=0)
    shipping_cost: Mapped[int] = mapped_column(default=0)
    infaq_rate_bps: Mapped[int]
    infaq_amount: Mapped[int] = mapped_column(default=0)
    recipient_name: Mapped[str] = mapped_column(String(100))
    recipient_phone: Mapped[str] = mapped_column(String(20))
    address: Mapped[str | None] = mapped_column(String(500))
    note: Mapped[str | None] = mapped_column(String(500))
    tracking_note: Mapped[str | None] = mapped_column(String(300))
    deadline_at: Mapped[datetime | None]
    extended_at: Mapped[datetime | None]
    reminded_at: Mapped[datetime | None]
    # No foreign key: payments already point at orders and SQLite cannot add a cycle later.
    paid_payment_id: Mapped[int | None]


class OrderItem(Created, Base):
    __tablename__ = "order_items"
    __table_args__ = (non_negative("price"), CheckConstraint("qty > 0", name="qty_positive"))

    order_id: Mapped[int] = mapped_column(fk("orders.id"), index=True)
    product_id: Mapped[int] = mapped_column(fk("products.id"))
    name: Mapped[str] = mapped_column(String(120))
    price: Mapped[int]
    qty: Mapped[int]


class OrderEvent(Created, Base):
    __tablename__ = "order_events"

    order_id: Mapped[int] = mapped_column(fk("orders.id"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str] = mapped_column(String(20))
    actor_id: Mapped[int | None] = mapped_column(fk("users.id"))  # null means the system
    reason: Mapped[str | None] = mapped_column(String(500))


class Dispute(Timestamps, Base):
    __tablename__ = "disputes"
    __table_args__ = (
        one_of("status", DisputeStatus),
        one_of("resolution", Resolution),
        Index(
            "uq_disputes_open_order",
            "order_id",
            unique=True,
            sqlite_where=text("status = 'terbuka'"),
        ),
    )

    order_id: Mapped[int] = mapped_column(fk("orders.id"))
    opened_by: Mapped[int | None] = mapped_column(fk("users.id"))
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default=DisputeStatus.TERBUKA)
    resolution: Mapped[str | None] = mapped_column(String(10))
    resolved_by: Mapped[int | None] = mapped_column(fk("users.id"))
    resolved_at: Mapped[datetime | None]


class DisputeMessage(Created, Base):
    __tablename__ = "dispute_messages"

    dispute_id: Mapped[int] = mapped_column(fk("disputes.id"), index=True)
    author_id: Mapped[int] = mapped_column(fk("users.id"))
    body: Mapped[str] = mapped_column(Text)
    file_id: Mapped[int | None] = mapped_column(fk("files.id"))
