import hashlib
import hmac
import json
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update
from sqlalchemy.orm import Session

from app.core import app_settings
from app.core.config import get_settings
from app.core.db import write_session
from app.core.enums import Account, FileKind, OrderStatus, Role
from app.core.time import WIB, now_utc
from app.ledger import service as ledger
from app.models import (
    AdminAlert,
    AuditLog,
    EmailOutbox,
    Order,
    Payment,
    Refund,
    StoredFile,
    WebhookEvent,
)
from app.payment import buatqris, service
from app.payment.jobs import check_outstanding
from tests.factories import auth, make_business, make_order, make_product, make_user

TOTAL = 110_000


class FakeProvider:
    def __init__(self) -> None:
        self.status: dict[str, str] = {}
        self.calls: list[dict[str, str]] = []
        self.down = False

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        form = {key: values[0] for key, values in parse_qs(request.content.decode()).items()}
        self.calls.append(form)
        if self.down:
            raise httpx2.ConnectTimeout("down")
        if form["action"] == "api_create_qris":
            trx = f"BQ{len(self.status) + 1}"
            self.status[trx] = "pending"
            amount = int(form["amount"])
            data: dict[str, Any] = {
                "amount_uniq": 37,
                "qr_url": f"https://qr.test/{trx}",
                "expired_at": (now_utc() + timedelta(minutes=15)).astimezone(WIB).isoformat(),
            }
        else:
            trx, amount, data = form["transaction_id"], TOTAL, {}
        data |= {
            "transaction_id": trx,
            "status": self.status[trx],
            "amount": amount,
            "total_amount": amount + 37,
            "admin_fee": 770,
            "credit_amount": amount - 770,
        }
        return httpx2.Response(200, json={"success": True, "data": data})


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> FakeProvider:
    fake = FakeProvider()
    monkeypatch.setattr(buatqris, "transport", httpx2.MockTransport(fake))
    return fake


class Shop:
    def __init__(self, engine: Engine, client: TestClient) -> None:
        self.engine, self.client = engine, client
        self.buyer = make_user(engine)
        self.business = make_business(engine, make_user(engine))
        self.order = make_order(
            engine,
            self.buyer,
            self.business,
            make_product(engine, self.business),
            OrderStatus.MENUNGGU_BAYAR,
        )
        self.buyer_auth = auth(engine, self.buyer)
        self.admin = make_user(engine, Role.KEUANGAN)
        self.admin_auth = auth(engine, self.admin)
        self.url = f"/api/v1/orders/{self.order.id}"

    def pay(self) -> dict[str, Any]:
        response = self.client.post(f"{self.url}/payments", headers=self.buyer_auth)
        assert response.status_code == 200, response.text
        data: dict[str, Any] = response.json()["data"]
        return data

    def webhook(
        self, trx: str, status: str = "success", signed_with: str = "", **over: Any
    ) -> httpx2.Response:
        raw = json.dumps(
            {
                "event": f"payment.{status}",
                "transaction_id": trx,
                "status": status,
                "amount": TOTAL,
                "total_amount": TOTAL + 37,
                "credit_amount": TOTAL - 770,
                "admin_fee": 770,
                "fee_by": "buyer",
                "is_test": True,
                "paid_at": now_utc().isoformat(),
                **over,
            }
        ).encode()
        signature = hmac.new(
            (signed_with or "signing-test-secret").encode(), raw, hashlib.sha256
        ).hexdigest()
        return self.client.post(
            "/webhooks/buatqris",
            content=raw,
            headers={"X-BuatQris-Signature": f"sha256={signature}"},
        )

    def file(self, owner_id: int) -> int:
        with write_session(self.engine) as session:
            stored = StoredFile(
                owner_id=owner_id,
                kind=FileKind.BUKTI,
                path=f"bukti/{now_utc().timestamp()}",
                mime="application/pdf",
                size=1,
                sha256="0" * 64,
                encrypted=True,
            )
            session.add(stored)
        return stored.id

    def titipan(self) -> int:
        with Session(self.engine) as session:
            return ledger.balance(session, Account.TITIPAN)

    def status(self) -> str:
        with Session(self.engine) as session:
            return session.get_one(Order, self.order.id).status

    def rows(self, model: Any) -> list[Any]:
        with Session(self.engine) as session:
            return list(session.scalars(select(model).order_by(model.id)))

    def confirm(self, payment_id: int, amount: int, ref: str = "REF-1") -> httpx2.Response:
        return self.client.post(
            f"/api/v1/admin/payments/{payment_id}/confirm-manual",
            headers=self.admin_auth,
            json={
                "manual_ref": ref,
                "amount_received": amount,
                "proof_file_id": self.file(self.admin.id),
            },
        )


@pytest.fixture
def shop(engine: Engine, client: TestClient, provider: FakeProvider) -> Shop:
    return Shop(engine, client)


def test_create_then_webhook_pays_order_once_p7(shop: Shop, provider: FakeProvider) -> None:
    payment = shop.pay()
    assert payment["qr_url"] == "https://qr.test/BQ1"
    assert payment["expired_at"].endswith("+07:00")
    assert provider.calls[0]["test"] == "1"
    assert shop.pay()["id"] == payment["id"]  # S10: the active QR is reused
    assert len(provider.calls) == 1

    assert shop.webhook("BQ1").status_code == 200
    assert shop.status() == OrderStatus.DIBAYAR
    assert shop.titipan() == TOTAL - 770
    mails = len(shop.rows(EmailOutbox))

    assert shop.webhook("BQ1").status_code == 200
    assert shop.webhook("BQ1", "expired").status_code == 200
    assert shop.titipan() == TOTAL - 770
    assert len(shop.rows(EmailOutbox)) == mails
    assert shop.rows(Refund) == []
    assert [event.outcome for event in shop.rows(WebhookEvent)] == [
        "applied",
        "no_change",
        "no_change",
    ]
    listed = shop.client.get(f"{shop.url}/payments", headers=shop.buyer_auth).json()
    assert listed["data"][0]["status"] == "success"
    assert "credit_amount" not in listed["data"][0]


def test_bad_signature_and_oversize_are_rejected_p7(shop: Shop) -> None:
    shop.pay()
    assert shop.webhook("BQ1", signed_with="wrong").status_code == 401
    assert shop.client.post("/webhooks/buatqris", content=b"x" * 20_000).status_code == 413
    assert shop.titipan() == 0
    assert shop.rows(WebhookEvent) == []


@pytest.mark.parametrize(
    ("over", "outcome"),
    [
        ({"is_test": False}, "is_test_mismatch"),  # P8
        ({"amount": 1}, "amount_mismatch"),
        ({"transaction_id": "other"}, "unknown_transaction"),
        ({"event": "payment.failed"}, "invalid_payload"),
    ],
)
def test_untrusted_webhook_changes_nothing_p8(
    shop: Shop, over: dict[str, Any], outcome: str
) -> None:
    shop.pay()
    assert shop.webhook("BQ1", **over).status_code == 200
    assert shop.status() == OrderStatus.MENUNGGU_BAYAR
    assert shop.titipan() == 0
    assert shop.rows(WebhookEvent)[0].outcome == outcome
    assert len(shop.rows(AdminAlert)) == 1


def test_expired_qr_replaced_and_late_success_p1_p2_p3(shop: Shop) -> None:
    first = shop.pay()
    assert shop.webhook("BQ1", "expired").status_code == 200
    second = shop.pay()
    assert second["id"] != first["id"]
    shop.webhook("BQ1")
    assert shop.status() == OrderStatus.DIBAYAR
    shop.webhook("BQ2")
    assert shop.titipan() == 2 * (TOTAL - 770)
    [refund] = shop.rows(Refund)
    assert (refund.payment_id, refund.fault, refund.amount) == (
        second["id"],
        "duplicate",
        TOTAL + 37,
    )


def test_paid_after_cancellation_opens_refund_p9(shop: Shop) -> None:
    shop.pay()
    with write_session(shop.engine) as session:
        session.execute(update(Order).values(status=OrderStatus.BATAL))
    shop.webhook("BQ1")
    assert shop.status() == OrderStatus.BATAL
    assert shop.titipan() == TOTAL - 770
    assert shop.rows(Refund)[0].fault == "platform"
    assert shop.rows(Payment)[0].needs_refund


def test_create_guards_and_provider_failure_p10_p11(shop: Shop, provider: FakeProvider) -> None:
    other = auth(shop.engine, make_user(shop.engine))
    for path in ("payments", "check-payment"):
        assert shop.client.post(f"{shop.url}/{path}", headers=other).status_code == 404
    assert shop.client.get(f"{shop.url}/payments", headers=other).status_code == 404

    provider.down = True
    response = shop.client.post(f"{shop.url}/payments", headers=shop.buyer_auth)
    assert response.status_code == 502
    assert shop.rows(Payment)[0].status == "failed"

    provider.down = False
    with write_session(shop.engine) as session:
        app_settings.put(session, "payments_enabled", False, None)
    response = shop.client.post(f"{shop.url}/payments", headers=shop.buyer_auth)
    assert response.json()["error"]["code"] == "PAYMENTS_DISABLED"

    with write_session(shop.engine) as session:
        app_settings.put(session, "payments_enabled", True, None)
        session.execute(update(Order).values(status=OrderStatus.DITAWARKAN))
    response = shop.client.post(f"{shop.url}/payments", headers=shop.buyer_auth)
    assert response.status_code == 409


def test_check_payment_applies_and_throttles_p5(shop: Shop, provider: FakeProvider) -> None:
    shop.pay()
    check = f"{shop.url}/check-payment"
    assert shop.client.post(check, headers=shop.buyer_auth).json()["data"]["status"] == "pending"
    provider.status["BQ1"] = "success"
    assert shop.client.post(check, headers=shop.buyer_auth).json()["data"]["status"] == "pending"
    assert len(provider.calls) == 2  # create and one check
    with write_session(shop.engine) as session:
        session.execute(update(Payment).values(last_checked_at=now_utc() - timedelta(minutes=1)))
    assert shop.client.post(check, headers=shop.buyer_auth).json()["data"]["status"] == "success"
    assert shop.status() == OrderStatus.DIBAYAR
    assert shop.titipan() == TOTAL - 770


def test_job_and_refresh_recover_lost_webhook_p6_p10(shop: Shop, provider: FakeProvider) -> None:
    shop.pay()
    provider.down = True
    assert service.refresh_pending(shop.engine, get_settings(), shop.order.id) is (False)
    check_outstanding(shop.engine, get_settings())
    assert shop.status() == OrderStatus.MENUNGGU_BAYAR

    provider.down = False
    with write_session(shop.engine) as session:
        session.execute(update(Payment).values(status="expired"))
    provider.status["BQ1"] = "success"
    check_outstanding(shop.engine, get_settings())
    assert shop.status() == OrderStatus.DIBAYAR
    assert service.refresh_pending(shop.engine, get_settings(), shop.order.id)


def test_proof_submit_reject_and_roles_p4(shop: Shop) -> None:
    shop.pay()
    body = {"file_id": shop.file(shop.buyer.id), "note": "sudah transfer"}
    url = f"{shop.url}/payment-proof"
    proof = shop.client.post(url, headers=shop.buyer_auth, json=body).json()["data"]
    again = shop.client.post(url, headers=shop.buyer_auth, json=body).json()["data"]
    assert again["id"] == proof["id"]
    foreign = {"file_id": shop.file(shop.admin.id)}
    assert shop.client.post(url, headers=shop.buyer_auth, json=foreign).status_code == 422

    for path in ("payments", "payment-proofs", "webhook-events"):
        response = shop.client.get(f"/api/v1/admin/{path}", headers=shop.buyer_auth)
        assert response.status_code == 403
    verifier = auth(shop.engine, make_user(shop.engine, Role.VERIFIKATOR))
    assert shop.client.get("/api/v1/admin/payments", headers=verifier).status_code == 403

    queue = shop.client.get("/api/v1/admin/payment-proofs?status=menunggu", headers=shop.admin_auth)
    assert queue.json()["meta"]["total"] == 1
    reject = f"/api/v1/admin/payment-proofs/{proof['id']}/reject"
    for _ in range(2):
        response = shop.client.post(reject, headers=shop.admin_auth, json={"reason": "buram"})
        assert response.json()["data"]["decision"] == "ditolak"
    assert [row.action for row in shop.rows(AuditLog)] == ["payment.proof_rejected"]

    today = now_utc().astimezone(WIB).date()
    listed = shop.client.get(
        f"/api/v1/admin/payments?status=pending&business={shop.business.id}"
        f"&from={today}&to={today}",
        headers=shop.admin_auth,
    )
    assert listed.json()["meta"]["total"] == 1


def test_confirm_manual_without_unique_code_p4(shop: Shop, provider: FakeProvider) -> None:
    payment = shop.pay()
    provider.down = True
    assert shop.confirm(payment["id"], TOTAL).status_code == 502
    provider.down = False
    response = shop.confirm(payment["id"], TOTAL)
    assert response.status_code == 200, response.text
    assert response.json()["data"]["source"] == "manual"
    assert shop.status() == OrderStatus.DIBAYAR
    assert shop.titipan() == TOTAL - 770
    assert shop.confirm(payment["id"], TOTAL).status_code == 200
    assert shop.confirm(payment["id"], TOTAL, "REF-2").status_code == 409
    shop.webhook("BQ1")
    assert shop.titipan() == TOTAL - 770
    assert [row.action for row in shop.rows(AuditLog)] == ["payment.confirm_manual"]


def test_confirm_manual_wrong_amount_refunds_p4(shop: Shop) -> None:
    payment = shop.pay()
    assert shop.confirm(payment["id"], 50_000).status_code == 200
    assert shop.status() == OrderStatus.MENUNGGU_BAYAR
    assert shop.titipan() == 50_000 - 770
    [refund] = shop.rows(Refund)
    assert (refund.amount, refund.fault) == (50_000, "platform")
    other = shop.pay()
    assert shop.confirm(other["id"], TOTAL, "REF-1").status_code == 409


def test_webhook_event_marked_handled(shop: Shop) -> None:
    shop.webhook("unknown")
    events = shop.client.get(
        "/api/v1/admin/webhook-events?outcome=unknown_transaction&handled=false",
        headers=shop.admin_auth,
    ).json()["data"]
    url = f"/api/v1/admin/webhook-events/{events[0]['id']}"
    for _ in range(2):
        response = shop.client.patch(url, headers=shop.admin_auth)
        assert response.json()["data"]["handled_by"] == shop.admin.id
    assert len(shop.rows(AuditLog)) == 1
    missing = shop.client.patch("/api/v1/admin/webhook-events/999", headers=shop.admin_auth)
    assert missing.status_code == 404
