"""Regressions for the findings of the security and money reviews."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app import cli
from app.core import app_settings, files
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import FileKind, OrderStatus, Role
from app.core.time import now_utc
from app.models import Payment
from app.payment import service as payment_service
from tests import factories as f

API = "/api/v1"


def test_admin_cannot_order_so_cannot_judge_own_case(engine: Engine, client: TestClient) -> None:
    seller, verifier = f.make_user(engine), f.make_user(engine, Role.VERIFIKATOR)
    product = f.make_product(engine, f.make_business(engine, seller))

    response = client.post(
        f"{API}/orders",
        headers=f.auth(engine, verifier),
        json={
            "client_key": "admin-order",
            "items": [{"product_id": product.id, "qty": 1}],
            "delivery_method": "ambil",
            "recipient_name": "Admin",
            "recipient_phone": "081234567890",
        },
    )

    assert response.status_code == 403


def test_a_partner_or_buyer_cannot_be_made_admin(
    engine: Engine, client: TestClient, settings: Settings
) -> None:
    boss, seller = f.make_user(engine, Role.SUPERADMIN), f.make_user(engine)
    f.make_business(engine, seller)

    response = client.patch(
        f"{API}/admin/users/{seller.id}/role",
        headers=f.auth(engine, boss),
        json={"role": "verifikator", "reason": "uji"},
    )

    assert response.status_code == 409
    with pytest.raises(SystemExit), write_session(engine) as session:
        cli.create_admin(session, settings, seller.email, "X", Role.KEUANGAN)


def test_a_disabled_seller_takes_no_new_orders(engine: Engine, client: TestClient) -> None:
    seller = f.make_user(engine, disabled_at=now_utc())
    product = f.make_product(engine, f.make_business(engine, seller))

    detail = client.get(f"{API}/products/{product.slug}").json()["data"]

    assert detail["orderable"] is False


def test_invented_tokens_do_not_reset_the_address_limit(client: TestClient) -> None:
    statuses = [
        client.get(f"{API}/categories", headers={"Authorization": f"x{number}"}).status_code
        for number in range(301)
    ]

    assert statuses[-1] == 429


def test_finance_cannot_open_complaint_attachments(
    engine: Engine, client: TestClient, settings: Settings
) -> None:
    owner, finance = f.make_user(engine), f.make_user(engine, Role.KEUANGAN)
    with write_session(engine) as session:
        stored = files.save_upload(session, settings, owner.id, FileKind.LAMPIRAN, b"%PDF-1.4 x")

    response = client.get(f"{API}/files/{stored.id}", headers=f.auth(engine, finance))

    assert response.status_code == 404


def test_admin_keeps_working_during_maintenance(engine: Engine, client: TestClient) -> None:
    admin, member = f.make_user(engine, Role.SUPERADMIN), f.make_user(engine)
    with write_session(engine) as session:
        app_settings.put(session, "maintenance_mode", True, admin.id)

    assert client.get(f"{API}/me", headers=f.auth(engine, admin)).status_code == 200
    assert client.get(f"{API}/me", headers=f.auth(engine, member)).status_code == 503


def test_failed_refund_transfer_can_return_to_the_buyer(engine: Engine, client: TestClient) -> None:
    seller, buyer = f.make_user(engine), f.make_user(engine)
    finance = f.make_user(engine, Role.KEUANGAN)
    business = f.make_business(engine, seller)
    order, _ = f.make_paid_order(
        engine, buyer, business, f.make_product(engine, business), OrderStatus.SELESAI
    )
    money, shopper = f.auth(engine, finance), f.auth(engine, buyer)
    refund = client.post(
        f"{API}/admin/orders/{order.id}/refund",
        headers=money,
        json={"reason": "barang rusak", "fault": "seller"},
    ).json()["data"]
    account = {"bank_name": "BSI", "account_number": "123456789", "account_holder": "Budi"}
    destination = f"{API}/refunds/{refund['id']}/destination"
    assert client.patch(destination, headers=shopper, json=account).status_code == 200
    base = f"{API}/admin/refunds/{refund['id']}"
    assert client.post(f"{base}/process", headers=money).status_code == 200
    changed = {**account, "account_number": "999999999"}
    assert client.patch(destination, headers=shopper, json=changed).status_code == 409

    reopened = client.post(f"{base}/reopen", headers=money, json={"reason": "rekening salah"})

    assert reopened.json()["data"]["status"] == "menunggu_data"
    assert client.patch(destination, headers=shopper, json=changed).status_code == 200


def test_locally_expired_qr_is_still_checked_before_cancelling(
    engine: Engine, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    seller, buyer = f.make_user(engine), f.make_user(engine)
    business = f.make_business(engine, seller)
    order = f.make_order(
        engine, buyer, business, f.make_product(engine, business), OrderStatus.MENUNGGU_BAYAR
    )
    with write_session(engine) as session:
        payment = Payment(
            order_id=order.id,
            transaction_id="TRX-OLD",
            amount=110_000,
            fee_by="buyer",
            status="expired",
            expired_at=now_utc() - timedelta(minutes=5),
        )
        session.add(payment)
    checked: list[int] = []

    def unreachable(_engine: Engine, _settings: Settings, payment_id: int) -> bool:
        checked.append(payment_id)
        return False

    monkeypatch.setattr(payment_service, "check", unreachable)

    assert payment_service.refresh_pending(engine, settings, order.id) is False
    assert checked == [payment.id]
