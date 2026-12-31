"""Builders for test data. Each call runs its own write transaction and returns the row."""

from datetime import timedelta
from itertools import count
from typing import Any

from sqlalchemy import Engine

from app.core.crypto import sha256_hex
from app.core.db import write_session
from app.core.enums import (
    BusinessStatus,
    DeliveryMethod,
    OrderStatus,
    Party,
    PaymentStatus,
    ProductKind,
    ProductStatus,
    Role,
    SessionKind,
)
from app.core.time import now_utc
from app.ledger import service as ledger
from app.models import (
    AgreementSignature,
    AgreementVersion,
    AuthSession,
    Business,
    Category,
    Order,
    OrderEvent,
    OrderItem,
    Payment,
    Product,
    User,
)

_sequence = count(1)


def make_user(engine: Engine, role: Role = Role.USER, **values: Any) -> User:
    number = next(_sequence)
    with write_session(engine) as session:
        user = User(
            **{
                "name": f"User {number}",
                "email": f"user{number}@forbis.test",
                "phone": "+6281234567890",
                "role": role,
                "email_verified_at": now_utc(),
                **values,
            }
        )
        session.add(user)
    return user


def auth(engine: Engine, user: User) -> dict[str, str]:
    """A ready-made Authorization header; admins get a TOTP-verified admin session."""
    token = f"token-{next(_sequence)}-{user.id}"
    now = now_utc()
    with write_session(engine) as session:
        session.add(
            AuthSession(
                token_hash=sha256_hex(token.encode()),
                user_id=user.id,
                kind=SessionKind.USER if user.role == Role.USER else SessionKind.ADMIN,
                expires_at=now + timedelta(hours=1),
                absolute_expires_at=now + timedelta(hours=1),
                last_seen_at=now,
                ip="127.0.0.1",
            )
        )
    return {"Authorization": f"Bearer {token}"}


def make_business(
    engine: Engine, owner: User, status: BusinessStatus = BusinessStatus.AKTIF, **values: Any
) -> Business:
    number = next(_sequence)
    with write_session(engine) as session:
        business = Business(
            **{
                "owner_id": owner.id,
                "status": status,
                "name": f"Usaha {number}",
                "slug": f"usaha-{number}",
                "city": "Bandung",
                "whatsapp": "+6281234567890",
                "bank_name": "BSI",
                "bank_account": "1234567890",
                "bank_holder": owner.name,
                "nib": "1234567890123",
                **values,
            }
        )
        session.add(business)
    return business


def make_category(engine: Engine, **values: Any) -> Category:
    number = next(_sequence)
    with write_session(engine) as session:
        category = Category(
            **{"name": f"Kategori {number}", "slug": f"kategori-{number}", **values}
        )
        session.add(category)
    return category


def make_product(
    engine: Engine, business: Business, category: Category | None = None, **values: Any
) -> Product:
    category = category or make_category(engine)
    number = next(_sequence)
    with write_session(engine) as session:
        product = Product(
            **{
                "business_id": business.id,
                "category_id": category.id,
                "kind": ProductKind.PRODUK,
                "name": f"Produk {number}",
                "slug": f"produk-{number}",
                "price": 100_000,
                "status": ProductStatus.AKTIF,
                **values,
            }
        )
        session.add(product)
    return product


def publish_agreement(engine: Engine, version: str = "1.0", **values: Any) -> AgreementVersion:
    with write_session(engine) as session:
        record = AgreementVersion(
            **{
                "version": version,
                "content": f"# Perjanjian {{{{AGREEMENT_NUMBER}}}}\nVersi: {version}",
                "sha256": sha256_hex(version.encode()),
                "published_at": now_utc() - timedelta(minutes=1),
                **values,
            }
        )
        session.add(record)
    return record


def sign_agreement(
    engine: Engine,
    version: AgreementVersion,
    business: Business,
    signer: User,
    party: Party = Party.SELLER,
) -> None:
    with write_session(engine) as session:
        session.add(
            AgreementSignature(
                version_id=version.id,
                business_id=business.id,
                party=party,
                signer_id=signer.id,
                signed_name=signer.name,
                otp_id=1,
                ip="127.0.0.1",
            )
        )


def make_order(
    engine: Engine,
    buyer: User,
    business: Business,
    product: Product,
    status: OrderStatus = OrderStatus.DIAJUKAN,
    **values: Any,
) -> Order:
    """An order already in `status`. For paid states use `make_paid_order`."""
    number = next(_sequence)
    with write_session(engine) as session:
        order = Order(
            **{
                "buyer_id": buyer.id,
                "business_id": business.id,
                "client_key": f"key-{number}",
                "status": status,
                "delivery_method": DeliveryMethod.KURIR,
                "offer_version": 0 if status == OrderStatus.DIAJUKAN else 1,
                "subtotal": 100_000,
                "shipping_cost": 10_000,
                "infaq_rate_bps": 500,
                "infaq_amount": 5_000,
                "recipient_name": buyer.name,
                "recipient_phone": "+6281234567890",
                "address": "Jl. Contoh 1",
                **values,
            }
        )
        session.add(order)
        session.flush()
        session.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                name=product.name,
                price=order.subtotal,
                qty=1,
            )
        )
        session.add(OrderEvent(order_id=order.id, to_status=status, actor_id=buyer.id))
    return order


def make_paid_order(
    engine: Engine,
    buyer: User,
    business: Business,
    product: Product,
    status: OrderStatus = OrderStatus.DIBAYAR,
    **values: Any,
) -> tuple[Order, Payment]:
    """Paid through the ledger: Rp 110.000 received in full, infaq Rp 5.000."""
    order = make_order(engine, buyer, business, product, status, **values)
    number = next(_sequence)
    with write_session(engine) as session:
        total = order.subtotal + order.shipping_cost
        payment = Payment(
            order_id=order.id,
            transaction_id=f"trx-{number}",
            amount=total,
            total_amount=total + 37,
            amount_uniq=37,
            admin_fee=0,
            credit_amount=total,
            fee_by="buyer",
            status=PaymentStatus.SUCCESS,
            expired_at=now_utc() + timedelta(minutes=15),
            paid_at=now_utc(),
        )
        session.add(payment)
        session.flush()
        row = session.get_one(Order, order.id)
        row.paid_payment_id = payment.id
        ledger.record_paid(session, payment, business.id)
        if status == OrderStatus.SELESAI:
            ledger.complete(session, row)
    order.paid_payment_id = payment.id
    return order, payment
