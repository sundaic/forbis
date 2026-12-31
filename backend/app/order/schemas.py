from typing import Annotated

from fastapi import Path
from pydantic import BaseModel, Field, StringConstraints

from app.core.enums import DeliveryMethod
from app.core.schemas import Input, Name, Output, Phone, Reason
from app.core.time import WibDateTime

MAX_ID = 2**63 - 1
MAX_ITEMS = 50
MAX_QTY = 999
MAX_PRICE = 1_000_000_000

OrderId = Annotated[int, Path(ge=1, le=MAX_ID)]
Address = Annotated[str, StringConstraints(min_length=5, max_length=500)]
Note = Annotated[str, StringConstraints(max_length=500)]
TrackingNote = Annotated[str, StringConstraints(max_length=300)]
ItemId = Annotated[int, Field(ge=1, le=MAX_ID)]
Price = Annotated[int, Field(ge=0, le=MAX_PRICE)]


class CartItem(Input):
    product_id: ItemId
    qty: int = Field(ge=1, le=MAX_QTY)


class OrderCreate(Input):
    client_key: str = Field(min_length=8, max_length=64)
    items: list[CartItem] = Field(min_length=1, max_length=MAX_ITEMS)
    delivery_method: DeliveryMethod
    recipient_name: Name
    recipient_phone: Phone
    address: Address | None = None
    note: Note | None = None


class OrderUpdate(Input):
    recipient_name: Name | None = None
    recipient_phone: Phone | None = None
    address: Address | None = None


class AcceptOffer(Input):
    offer_version: int = Field(ge=1, le=MAX_ID)


class OfferItem(Input):
    id: ItemId
    price: Price


class Offer(Input):
    items: list[OfferItem] = Field(min_length=1, max_length=MAX_ITEMS)
    shipping_cost: Price
    note: Note | None = None


class Ship(Input):
    tracking_note: TrackingNote | None = None


class ReasonBody(Input):
    reason: Reason


class OrderSummary(BaseModel):
    id: int
    status: str
    delivery_method: str
    offer_version: int
    subtotal: int
    shipping_cost: int
    total: int
    business_id: int
    business_name: str | None
    created_at: WibDateTime
    deadline_at: WibDateTime | None


class ItemOut(Output):
    id: int
    product_id: int
    name: str
    price: int
    qty: int


class EventOut(BaseModel):
    from_status: str | None
    to_status: str
    actor: str  # pembeli / penjual / admin / sistem
    reason: str | None
    created_at: WibDateTime


class DisputeOut(Output):
    id: int
    status: str
    reason: str
    resolution: str | None
    created_at: WibDateTime
    resolved_at: WibDateTime | None


class OrderDetail(OrderSummary):
    buyer_id: int
    business_slug: str | None
    business_whatsapp: str | None
    infaq_amount: int
    recipient_name: str
    recipient_phone: str
    address: str | None
    note: str | None
    offer_note: str | None
    tracking_note: str | None
    extended_at: WibDateTime | None
    payment_status: str | None
    items: list[ItemOut]
    events: list[EventOut]
    dispute: DisputeOut | None
    # Seller view only: estimate until paid, then from the provider's figures.
    qris_fee_estimate: int | None = None
    net_amount: int | None = None
