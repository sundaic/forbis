"""GET me/data-export: only what belongs to the caller."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import crypto
from app.core.config import Settings
from app.models import (
    Business,
    Order,
    OrderItem,
    SellerIdentity,
    Ticket,
    User,
    UserConsent,
)
from app.support import service
from app.support.schemas import (
    DataExport,
    DisputeItemOut,
    ExportBusiness,
    ExportConsent,
    ExportIdentity,
    ExportOrder,
    ExportProfile,
    TicketDetail,
    TicketOut,
)


def _business(session: Session, settings: Settings, user_id: int) -> ExportBusiness | None:
    business = session.scalar(select(Business).where(Business.owner_id == user_id))
    if business is None:
        return None
    result = ExportBusiness.model_validate(business)
    identity = session.scalar(
        select(SellerIdentity).where(SellerIdentity.business_id == business.id)
    )
    if identity is None:
        return result
    # The alumni reference is another person's data and the full NIK is never sent out.
    nik = identity.nik_encrypted and crypto.decrypt_text(settings, identity.nik_encrypted)
    return result.model_copy(
        update={
            "identity": ExportIdentity(
                legal_name=identity.legal_name,
                nik_masked=f"{'*' * (len(nik) - 4)}{nik[-4:]}" if nik else None,
                birth_place=identity.birth_place,
                birth_date=identity.birth_date,
                address=identity.address,
            )
        }
    )


ORDER_FIELDS = tuple(name for name in ExportOrder.model_fields if name != "items")


def _orders(session: Session, user_id: int) -> list[ExportOrder]:
    orders = session.scalars(
        select(Order).where(Order.buyer_id == user_id).order_by(Order.id)
    ).all()
    items: dict[int, list[DisputeItemOut]] = {}
    for item in session.scalars(
        select(OrderItem)
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.buyer_id == user_id)
        .order_by(OrderItem.id)
    ):
        items.setdefault(item.order_id, []).append(DisputeItemOut.model_validate(item))
    return [
        ExportOrder.model_validate(
            {
                **{
                    name: getattr(order, name)
                    for name in ExportOrder.model_fields
                    if name != "items"
                },
                "items": items.get(order.id, []),
            }
        )
        for order in orders
    ]


def build(session: Session, settings: Settings, user_id: int) -> DataExport:
    consents = session.scalars(
        select(UserConsent).where(UserConsent.user_id == user_id).order_by(UserConsent.id)
    )
    tickets = session.scalars(select(Ticket).where(Ticket.user_id == user_id).order_by(Ticket.id))
    return DataExport(
        profile=ExportProfile.model_validate(session.get_one(User, user_id)),
        consents=[ExportConsent.model_validate(consent) for consent in consents],
        orders=_orders(session, user_id),
        business=_business(session, settings, user_id),
        tickets=[
            TicketDetail(
                **TicketOut.model_validate(ticket).model_dump(),
                messages=service.ticket_messages(session, ticket),
            )
            for ticket in tickets
        ],
    )
