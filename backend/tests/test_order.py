from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select

from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import (
    Account,
    BusinessStatus,
    OrderStatus,
    PaymentStatus,
    ProductKind,
    Role,
)
from app.core.time import now_utc
from app.ledger import service as ledger
from app.models import (
    AdminAlert,
    AuditLog,
    Business,
    EmailOutbox,
    Order,
    Payment,
    Product,
    User,
)
from app.order import jobs, state
from app.payment import service as payment_service
from tests.factories import (
    auth,
    make_business,
    make_order,
    make_paid_order,
    make_product,
    make_user,
    publish_agreement,
)


class World:
    def __init__(self, engine: Engine, client: TestClient) -> None:
        self.engine, self.client = engine, client
        self.buyer: User = make_user(engine)
        self.seller: User = make_user(engine)
        self.business: Business = make_business(engine, self.seller)
        self.product: Product = make_product(engine, self.business)
        self.as_buyer = auth(engine, self.buyer)
        self.as_seller = auth(engine, self.seller)

    def body(self, **values: Any) -> dict[str, Any]:
        return {
            "client_key": "form-key-0001",
            "items": [{"product_id": self.product.id, "qty": 1}],
            "delivery_method": "kurir",
            "recipient_name": "Budi",
            "recipient_phone": "081234567890",
            "address": "Jl. Melati 1",
            **values,
        }

    def post(self, path: str, headers: dict[str, str], json: Any = None) -> Any:
        return self.client.post(f"/api/v1/{path}", headers=headers, json=json)

    def get(self, path: str, headers: dict[str, str]) -> Any:
        return self.client.get(f"/api/v1/{path}", headers=headers)

    def create(self, **values: Any) -> dict[str, Any]:
        response = self.post("orders", self.as_buyer, self.body(**values))
        assert response.status_code == 201, response.text
        data: dict[str, Any] = response.json()["data"]
        return data

    def offer_body(
        self, order: dict[str, Any], price: int = 100_000, shipping: int = 10_000
    ) -> Any:
        return {
            "items": [{"id": item["id"], "price": price} for item in order["items"]],
            "shipping_cost": shipping,
        }

    def offer(self, order: dict[str, Any], price: int = 100_000, shipping: int = 10_000) -> Any:
        return self.post(
            f"me/sales/{order['id']}/offer",
            self.as_seller,
            self.offer_body(order, price, shipping),
        )

    def existing(self, status: OrderStatus, **values: Any) -> Order:
        return make_order(self.engine, self.buyer, self.business, self.product, status, **values)

    def paid(self, status: OrderStatus = OrderStatus.DIBAYAR, **values: Any) -> Order:
        return make_paid_order(
            self.engine, self.buyer, self.business, self.product, status, **values
        )[0]

    def row(self, order_id: int) -> Order:
        with write_session(self.engine) as session:
            return session.get_one(Order, order_id)

    def mails(self) -> list[tuple[str, str]]:
        with write_session(self.engine) as session:
            rows = session.scalars(select(EmailOutbox).order_by(EmailOutbox.id))
            return [(row.to, row.subject) for row in rows]

    def balances(self) -> tuple[int, int, int]:
        with write_session(self.engine) as session:
            return (
                ledger.balance(session, Account.TITIPAN),
                ledger.balance(session, Account.PENJUAL, self.business.id),
                ledger.balance(session, Account.INFAQ),
            )


@pytest.fixture
def world(engine: Engine, client: TestClient) -> World:
    return World(engine, client)


def pay(engine: Engine, order_id: int) -> None:
    """The payment module's step: money received, order becomes `dibayar`."""
    with write_session(engine) as session:
        order = session.get_one(Order, order_id)
        total = order.subtotal + order.shipping_cost
        payment = Payment(
            order_id=order.id,
            transaction_id=f"pay-{order.id}",
            amount=total,
            total_amount=total,
            credit_amount=total,
            fee_by="buyer",
            status=PaymentStatus.SUCCESS,
            expired_at=now_utc(),
            paid_at=now_utc(),
        )
        session.add(payment)
        session.flush()
        ledger.record_paid(session, payment, order.business_id)
        state.transition(
            session, order, OrderStatus.DIBAYAR, actor_id=None, paid_payment_id=payment.id
        )


def test_full_flow_from_submission_to_completion_updates_ledger(world: World) -> None:
    order = world.create()
    assert (order["status"], order["subtotal"], order["offer_version"]) == ("diajukan", 100_000, 0)

    offered = world.offer(order).json()["data"]
    assert (offered["status"], offered["total"], offered["infaq_amount"]) == (
        "ditawarkan",
        110_000,
        5_000,
    )
    assert (offered["qris_fee_estimate"], offered["net_amount"]) == (0, 105_000)

    accepted = world.post(f"orders/{order['id']}/accept", world.as_buyer, {"offer_version": 1})
    assert accepted.json()["data"]["status"] == "menunggu_bayar"
    assert accepted.json()["data"]["net_amount"] is None
    pay(world.engine, order["id"])
    assert world.balances() == (110_000, 0, 0)

    shipped = world.post(
        f"me/sales/{order['id']}/ship", world.as_seller, {"tracking_note": "JNE 123"}
    ).json()["data"]
    assert (shipped["status"], shipped["payment_status"]) == ("dikirim", "success")

    for _ in range(2):  # the retry must not post the ledger twice
        done = world.post(f"orders/{order['id']}/complete", world.as_buyer)
        assert done.status_code == 200, done.text
        assert done.json()["data"]["status"] == "selesai"
    assert world.balances() == (0, 105_000, 5_000)
    actors = [event["actor"] for event in done.json()["data"]["events"]]
    assert actors == ["pembeli", "penjual", "pembeli", "sistem", "penjual", "pembeli"]
    recipients = [to for to, _ in world.mails()]
    assert recipients == [
        world.seller.email,  # new order
        world.buyer.email,  # offer
        world.seller.email,  # accepted
        world.buyer.email,  # shipped
        world.seller.email,  # completed
    ]


def test_O1_same_client_key_returns_the_existing_order(world: World) -> None:
    first = world.create()
    second = world.create(note="kirim ulang")
    assert second["id"] == first["id"]
    assert world.get("orders", world.as_buyer).json()["meta"]["total"] == 1


def test_O2_ordering_from_own_business_is_rejected(world: World) -> None:
    response = world.post("orders", world.as_seller, world.body())
    assert response.status_code == 409


def test_create_validates_items_and_address(world: World) -> None:
    other = make_business(world.engine, make_user(world.engine))
    foreign = make_product(world.engine, other)
    both = [{"product_id": p, "qty": 1} for p in (world.product.id, foreign.id)]
    twice = [{"product_id": world.product.id, "qty": 1}] * 2
    for values in ({"items": both}, {"items": twice}, {"address": None}):
        response = world.post("orders", world.as_buyer, world.body(**values))
        assert response.status_code == 422, values
    assert world.create(delivery_method="ambil", address=None)["address"] is None


@pytest.mark.parametrize(
    ("values", "status"),
    [
        ({"status": "draf"}, 404),
        ({"deleted_at": now_utc()}, 404),
        ({"taken_down_at": now_utc()}, 404),
        ({"available": False}, 409),
    ],
    ids=["draft", "K2_deleted", "taken_down", "K3_out_of_stock"],
)
def test_unorderable_products(world: World, values: dict[str, Any], status: int) -> None:
    product = make_product(world.engine, world.business, **values)
    body = world.body(items=[{"product_id": product.id, "qty": 1}])
    assert world.post("orders", world.as_buyer, body).status_code == status


def test_U6_closed_business_and_U12_unsigned_agreement_block_orders(world: World) -> None:
    closed = make_business(world.engine, make_user(world.engine), is_open=False)
    product = make_product(world.engine, closed, kind=ProductKind.PRODUK)
    body = world.body(items=[{"product_id": product.id, "qty": 1}])
    assert world.post("orders", world.as_buyer, body).status_code == 409

    publish_agreement(world.engine, deadline_at=now_utc() - timedelta(days=1))
    response = world.post("orders", world.as_buyer, world.body())
    assert response.json()["error"]["code"] == "AGREEMENT_NOT_ACCEPTED"


def test_O15_open_order_limit(world: World) -> None:
    for number in range(10):
        world.existing(OrderStatus.DIAJUKAN, client_key=f"seed-{number}")
    assert world.post("orders", world.as_buyer, world.body()).status_code == 409


def test_other_users_orders_are_404_and_seller_routes_need_a_business(world: World) -> None:
    order = world.create()
    stranger = make_user(world.engine)
    as_stranger = auth(world.engine, stranger)
    assert world.get(f"orders/{order['id']}", as_stranger).status_code == 404
    for action in ("cancel", "complete", "extend"):
        assert world.post(f"orders/{order['id']}/{action}", as_stranger).status_code == 404
    assert world.get(f"orders/{order['id']}", world.as_seller).status_code == 404
    assert world.get("me/sales", as_stranger).status_code == 403
    assert world.get("orders", as_stranger).json()["data"] == []

    make_business(world.engine, stranger)
    assert world.get(f"me/sales/{order['id']}", as_stranger).status_code == 404
    response = world.post(f"me/sales/{order['id']}/offer", as_stranger, world.offer_body(order))
    assert response.status_code == 404
    assert world.get("me/sales", world.as_seller).json()["data"][0]["id"] == order["id"]


def test_suspended_seller_cannot_offer(world: World) -> None:
    order = world.create()
    with write_session(world.engine) as session:
        session.get_one(Business, world.business.id).status = BusinessStatus.DITANGGUHKAN
    assert world.offer(order).status_code == 403
    assert world.get(f"me/sales/{order['id']}", world.as_seller).status_code == 200


def test_O8_address_editable_only_while_diajukan(world: World) -> None:
    order = world.create()
    url = f"/api/v1/orders/{order['id']}"
    changed = world.client.patch(url, headers=world.as_buyer, json={"address": "Jl. Baru 2"})
    assert changed.json()["data"]["address"] == "Jl. Baru 2"
    removed = world.client.patch(url, headers=world.as_buyer, json={"address": None})
    assert removed.status_code == 422
    world.offer(order)
    late = world.client.patch(url, headers=world.as_buyer, json={"address": "Jl. Lain 3"})
    assert late.status_code == 409


def test_O4_accept_must_match_the_latest_offer(world: World) -> None:
    order = world.create()
    accept = f"orders/{order['id']}/accept"
    world.offer(order)
    assert world.offer(order).json()["data"]["offer_version"] == 1  # identical retry
    assert world.offer(order, price=120_000).json()["data"]["offer_version"] == 2
    assert world.post(accept, world.as_buyer, {"offer_version": 1}).status_code == 409
    for _ in range(2):
        response = world.post(accept, world.as_buyer, {"offer_version": 2})
        assert response.json()["data"]["status"] == "menunggu_bayar"
    # O5: no revision once accepted.
    assert world.offer(order, price=90_000).status_code == 409


def test_O6_O9_offer_limits(world: World) -> None:
    order = world.create()
    assert world.offer(order, price=999, shipping=0).status_code == 422
    assert world.offer(order, price=5_000_000, shipping=1).status_code == 422
    missing = {"items": [{"id": 999_999, "price": 1000}], "shipping_cost": 0}
    response = world.post(f"me/sales/{order['id']}/offer", world.as_seller, missing)
    assert response.status_code == 422
    pickup = world.create(client_key="form-key-0002", delivery_method="ambil")
    assert world.offer(pickup, shipping=5_000).status_code == 422
    assert world.offer(pickup, shipping=0).status_code == 200


def test_qris_fee_estimate_when_seller_bears_it(
    world: World, client: TestClient, settings: Settings
) -> None:
    client.app.state.settings = settings.model_copy(update={"buatqris_fee_by": "user"})  # type: ignore[attr-defined]
    order = world.create()
    data = world.offer(order).json()["data"]
    assert (data["qris_fee_estimate"], data["net_amount"]) == (770, 104_230)


def test_cancel_rules(world: World) -> None:
    order = world.create()
    for _ in range(2):
        response = world.post(f"orders/{order['id']}/cancel", world.as_buyer)
        assert response.json()["data"]["status"] == "batal"
    # A different actor is not retrying.
    other = world.post(f"me/sales/{order['id']}/cancel", world.as_seller, {"reason": "Stok habis"})
    assert other.status_code == 409
    paid = world.paid()
    assert world.post(f"orders/{paid.id}/cancel", world.as_buyer).status_code == 409
    assert world.post(f"orders/{paid.id}/complete", world.as_buyer).status_code == 409


def test_O12_extend_once_adds_the_original_window(world: World) -> None:
    deadline = now_utc() + timedelta(days=1)
    order = world.paid(OrderStatus.DIKIRIM, deadline_at=deadline)
    for _ in range(2):
        assert world.post(f"orders/{order.id}/extend", world.as_buyer).status_code == 200
    assert world.row(order.id).deadline_at == deadline + timedelta(days=7)
    unpaid = world.existing(OrderStatus.DITAWARKAN)
    assert world.post(f"orders/{unpaid.id}/extend", world.as_buyer).status_code == 409


@pytest.mark.parametrize("side", ["buyer", "O10_seller"])
def test_dispute_holds_the_money(world: World, side: str) -> None:
    order = world.paid()
    if side == "buyer":
        path, headers, other = f"orders/{order.id}/dispute", world.as_buyer, world.seller
    else:
        path, headers, other = f"me/sales/{order.id}/dispute", world.as_seller, world.buyer
    for _ in range(2):
        response = world.post(path, headers, {"reason": "Barang tidak sesuai"})
        assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["status"], data["dispute"]["status"]) == ("komplain", "terbuka")
    assert [to for to, _ in world.mails()] == [other.email, "admin@forbis.test"]
    assert world.balances() == (110_000, 0, 0)
    # Neither side can move a disputed order on their own.
    assert world.post(f"me/sales/{order.id}/ship", world.as_seller, {}).status_code == 409
    assert world.post(f"orders/{order.id}/complete", world.as_buyer).status_code == 409


def test_admin_complete_and_cancel(world: World) -> None:
    verifier = auth(world.engine, make_user(world.engine, Role.VERIFIKATOR))
    finance = auth(world.engine, make_user(world.engine, Role.KEUANGAN))
    shipped = world.paid(OrderStatus.DIKIRIM)
    reason = {"reason": "Pembeli tidak merespons"}
    assert world.get("admin/orders", finance).json()["meta"]["total"] == 1
    assert world.get(f"admin/orders/{shipped.id}", finance).status_code == 200
    assert world.get("admin/orders", world.as_buyer).status_code == 403
    assert world.post(f"admin/orders/{shipped.id}/complete", finance, reason).status_code == 403
    assert world.post(f"admin/orders/{shipped.id}/cancel", verifier, reason).status_code == 409
    for _ in range(2):
        response = world.post(f"admin/orders/{shipped.id}/complete", verifier, reason)
        assert response.json()["data"]["status"] == "selesai"
    assert world.balances() == (0, 105_000, 5_000)

    unpaid = world.existing(OrderStatus.MENUNGGU_BAYAR)
    assert world.post(f"admin/orders/{unpaid.id}/complete", verifier, reason).status_code == 409
    cancelled = world.post(f"admin/orders/{unpaid.id}/cancel", verifier, reason)
    assert cancelled.json()["data"]["status"] == "batal"
    with write_session(world.engine) as session:
        actions = session.scalars(select(AuditLog.action).order_by(AuditLog.id)).all()
    assert actions == ["order.complete", "order.cancel"]


def test_O3_P10_expired_orders_are_cancelled_unless_provider_is_down(
    world: World, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    past = now_utc() - timedelta(minutes=1)
    stale = world.existing(OrderStatus.DIAJUKAN, deadline_at=past)
    waiting = world.existing(OrderStatus.MENUNGGU_BAYAR, deadline_at=past)
    fresh = world.existing(OrderStatus.DITAWARKAN, deadline_at=now_utc() + timedelta(hours=1))
    reachable = False
    monkeypatch.setattr(payment_service, "refresh_pending", lambda *_: reachable)

    jobs.cancel_expired(world.engine, settings)
    assert world.row(stale.id).status == "batal"
    assert world.row(waiting.id).status == "menunggu_bayar"
    assert world.row(fresh.id).status == "ditawarkan"

    reachable = True
    jobs.cancel_expired(world.engine, settings)
    assert world.row(waiting.id).status == "batal"


def test_P7_payment_found_during_refresh_keeps_the_order(
    world: World, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    order = world.existing(OrderStatus.MENUNGGU_BAYAR, deadline_at=now_utc() - timedelta(minutes=1))

    def paid_now(engine: Engine, _settings: Settings, order_id: int) -> bool:
        pay(engine, order_id)
        return True

    monkeypatch.setattr(payment_service, "refresh_pending", paid_now)
    jobs.cancel_expired(world.engine, settings)
    assert world.row(order.id).status == "dibayar"


def test_O13_shipped_orders_complete_automatically(world: World, settings: Settings) -> None:
    order = world.paid(OrderStatus.DIKIRIM, deadline_at=now_utc() - timedelta(minutes=1))
    jobs.complete_shipped(world.engine, settings)
    jobs.complete_shipped(world.engine, settings)
    assert world.row(order.id).status == "selesai"
    assert world.balances() == (0, 105_000, 5_000)


def test_O11_one_reminder_before_the_deadline(world: World, settings: Settings) -> None:
    soon = now_utc() + timedelta(hours=3)
    world.existing(OrderStatus.DIAJUKAN, deadline_at=soon)
    world.existing(OrderStatus.DIKIRIM, deadline_at=soon)
    world.existing(OrderStatus.MENUNGGU_BAYAR, deadline_at=now_utc() + timedelta(hours=20))
    world.existing(OrderStatus.DITAWARKAN, deadline_at=now_utc() + timedelta(days=2))
    jobs.remind(world.engine, settings)
    jobs.remind(world.engine, settings)
    assert [to for to, _ in world.mails()] == [world.seller.email, world.buyer.email]


def test_unshipped_after_seven_days_alerts_once(
    world: World, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    order = world.paid()
    jobs.flag_unshipped(world.engine, settings)
    with write_session(world.engine) as session:
        assert session.scalars(select(AdminAlert)).all() == []
    # order_events is append-only, so shorten the window instead of ageing the event.
    monkeypatch.setattr(jobs, "UNSHIPPED_AFTER", timedelta(0))
    jobs.flag_unshipped(world.engine, settings)
    with write_session(world.engine) as session:
        session.scalars(select(AdminAlert)).one().acknowledged_at = now_utc()
    jobs.flag_unshipped(world.engine, settings)
    with write_session(world.engine) as session:
        assert session.scalars(select(AdminAlert.key)).all() == [f"order_unshipped:{order.id}"]


def test_order_lists_filter_by_text_and_date(engine: Engine, client: TestClient) -> None:
    seller, buyer = make_user(engine), make_user(engine)
    business = make_business(engine, seller)
    order = make_order(engine, buyer, business, make_product(engine, business, name="Sarung"))
    headers = auth(engine, buyer)

    def ids(query: str) -> list[int]:
        response = client.get(f"/api/v1/orders?{query}", headers=headers)
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["data"]]

    assert ids("q=sar") == [order.id]
    assert ids(f"q={order.id}") == [order.id]
    assert ids("q=%25") == []
    assert ids("to=2000-01-01") == []
    assert ids("from=2000-01-01") == [order.id]
