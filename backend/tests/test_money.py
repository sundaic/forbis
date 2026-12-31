from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, update

from app.core import files
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import (
    Account,
    BusinessStatus,
    DisputeStatus,
    FileKind,
    OrderStatus,
    RefundFault,
    Role,
)
from app.core.time import now_utc
from app.ledger import service as ledger
from app.ledger.jobs import alert_overdue_refunds
from app.models import (
    AdminAlert,
    AuditLog,
    Business,
    Dispute,
    Order,
    Payment,
    Reconciliation,
    Refund,
    User,
)
from app.order import state
from tests.factories import auth, make_business, make_paid_order, make_product, make_user

API = "/api/v1"
DESTINATION = {"bank_name": "BSI", "account_number": "7001234567", "account_holder": "Pembeli"}
PDF = b"%PDF-1.4 bukti transfer"
REDACTED = b"%PDF-1.4 rekening ditutup"


class World:
    """One seller with a business, one buyer and one finance admin."""

    def __init__(self, client: TestClient, engine: Engine, settings: Settings) -> None:
        self.client, self.engine, self.settings = client, engine, settings
        self.seller = make_user(engine)
        self.buyer = make_user(engine)
        self.finance = make_user(engine, Role.KEUANGAN)
        self.business = make_business(engine, self.seller)
        self.product = make_product(engine, self.business)
        self.fin = auth(engine, self.finance)
        self.sell = auth(engine, self.seller)
        self.buy = auth(engine, self.buyer)

    def order(self, status: OrderStatus = OrderStatus.SELESAI) -> Order:
        """Rp 110.000 paid and received; completed orders give the seller Rp 105.000."""
        order, _ = make_paid_order(self.engine, self.buyer, self.business, self.product, status)
        return order

    def proof(self, owner: User | None = None, content: bytes = PDF) -> int:
        with write_session(self.engine) as session:
            return files.save_upload(
                session, self.settings, (owner or self.finance).id, FileKind.BUKTI, content
            ).id

    def balance(self, account: Account) -> int:
        with write_session(self.engine) as session:
            return ledger.balance(session, account)

    def reconcile(self, money: int) -> dict[str, Any]:
        body = {"buatqris_balance": money, "bank_balance": 0, "in_transit": 0}
        response = self.client.post(f"{API}/admin/reconciliations", json=body, headers=self.fin)
        assert response.status_code == 201, response.text
        result: dict[str, Any] = response.json()["data"]
        return result

    def post(self, path: str, body: dict[str, Any] | None = None, status: int = 200) -> Any:
        response = self.client.post(f"{API}{path}", json=body, headers=self.fin)
        assert response.status_code == status, response.text
        return response.json()

    def pay_out(self, amount: int, fee: int = 2500, status: int = 201) -> Any:
        body = {"business_id": self.business.id, "amount": amount, "bank_fee": fee}
        return self.post("/admin/payouts", body, status)

    def edit_business(self, **values: Any) -> None:
        with write_session(self.engine) as session:
            session.execute(
                update(Business).where(Business.id == self.business.id).values(**values)
            )


@pytest.fixture
def world(client: TestClient, engine: Engine, settings: Settings) -> World:
    return World(client, engine, settings)


def test_reconciliation_stays_zero_from_payment_to_payout_and_disbursement(world: World) -> None:
    order = world.order(OrderStatus.DIKIRIM)
    assert world.reconcile(110_000)["difference"] == 0

    with write_session(world.engine) as session:
        state.complete_order(session, session.get_one(Order, order.id), actor_id=world.buyer.id)
    assert world.reconcile(110_000)["difference"] == 0

    payout = world.pay_out(100_000)["data"]
    # Money has not left yet: still in the bank, counted as a payout in process.
    assert world.reconcile(110_000)["difference"] == 0
    body = {"proof_file_id": world.proof()}
    assert world.post(f"/admin/payouts/{payout['id']}/sent", body)["data"]["status"] == "terkirim"
    world.post(f"/admin/payouts/{payout['id']}/sent", body)
    assert world.reconcile(7_500)["difference"] == 0

    world.post(
        "/admin/disbursements",
        {
            "recipient": "LAZ",
            "amount": 5_000,
            "bank_fee": 0,
            "proof_file_id": world.proof(),
            "public_proof_file_id": world.proof(content=REDACTED),
        },
        201,
    )
    assert world.reconcile(2_500)["difference"] == 0
    assert world.balance(Account.PENJUAL) == 2_500
    assert world.balance(Account.INFAQ) == 0
    assert world.balance(Account.TITIPAN) == 0
    assert world.balance(Account.PLATFORM) == 0


def test_reconciliation_stays_zero_through_refund_of_finished_order_O14(world: World) -> None:
    order = world.order()
    path = f"/admin/orders/{order.id}/refund"
    body = {"reason": "Barang rusak", "fault": "seller"}
    refund = world.post(path, body)["data"]
    assert world.post(path, body)["data"]["id"] == refund["id"]
    assert (refund["status"], refund["amount"]) == ("menunggu_data", 110_037)
    assert world.reconcile(110_000)["difference"] == 0

    world.post(f"/admin/refunds/{refund['id']}/process", status=409)  # F3: no destination yet
    url = f"{API}/refunds/{refund['id']}/destination"
    assert world.client.patch(url, json=DESTINATION, headers=world.buy).status_code == 200
    assert world.post(f"/admin/refunds/{refund['id']}/process")["data"]["status"] == "diproses"
    world.post(f"/admin/refunds/{refund['id']}/process")
    changed = world.client.patch(
        url, json={**DESTINATION, "account_number": "999999"}, headers=world.buy
    )
    assert changed.status_code == 409
    # F4: nothing is booked until the transfer really happened.
    assert world.balance(Account.TITIPAN) == 110_000

    sent = {"bank_fee": 2_500, "proof_file_id": world.proof()}
    assert world.post(f"/admin/refunds/{refund['id']}/sent", sent)["data"]["status"] == "terkirim"
    world.post(f"/admin/refunds/{refund['id']}/sent", sent)

    assert world.balance(Account.TITIPAN) == 0
    assert world.balance(Account.INFAQ) == 0
    # F8: unique code and fee are the seller's fault here, the balance goes negative.
    assert world.balance(Account.PENJUAL) == -2_537
    # Top up the account so the bank can hold what is left after the transfer.
    top_up = {"account": "platform", "amount": 10_000, "reference": "modal-1", "note": "Modal"}
    world.post("/admin/ledger-adjustments", top_up, 201)
    assert world.reconcile(10_000 + 110_000 - 110_037 - 2_500)["difference"] == 0


def test_platform_fault_refund_is_borne_by_platform(world: World) -> None:
    order = world.order()
    refund = world.post(
        f"/admin/orders/{order.id}/refund", {"reason": "Salah sistem", "fault": "platform"}
    )["data"]
    world.client.patch(
        f"{API}/refunds/{refund['id']}/destination", json=DESTINATION, headers=world.buy
    )
    world.post(f"/admin/refunds/{refund['id']}/process")
    world.post(
        f"/admin/refunds/{refund['id']}/sent", {"bank_fee": 0, "proof_file_id": world.proof()}
    )
    assert world.balance(Account.PENJUAL) == 0
    assert world.balance(Account.PLATFORM) == -37


def test_refund_endpoint_rejects_unfinished_orders_and_duplicate_fault(world: World) -> None:
    order = world.order(OrderStatus.DIKIRIM)
    path = f"/admin/orders/{order.id}/refund"
    world.post(path, {"reason": "belum selesai", "fault": "seller"}, 409)
    world.post(path, {"reason": "belum selesai", "fault": "duplicate"}, 422)


def test_refund_is_visible_only_to_order_parties(world: World) -> None:
    order = world.order()
    refund = world.post(
        f"/admin/orders/{order.id}/refund", {"reason": "Barang rusak", "fault": "seller"}
    )["data"]
    stranger = auth(world.engine, make_user(world.engine))
    url = f"{API}/refunds/{refund['id']}/destination"
    assert world.client.patch(url, json=DESTINATION, headers=stranger).status_code == 404
    assert world.client.patch(url, json=DESTINATION, headers=world.sell).status_code == 404
    assert world.client.patch(url, json=DESTINATION, headers=world.buy).status_code == 200

    listing = f"{API}/orders/{order.id}/refunds"
    assert world.client.get(listing, headers=stranger).status_code == 404
    mine = world.client.get(listing, headers=world.buy).json()["data"]
    assert mine[0]["destination"] == DESTINATION
    seller_view = world.client.get(listing, headers=world.sell).json()["data"]
    assert seller_view[0]["destination"] is None

    detail = world.client.get(f"{API}/admin/refunds/{refund['id']}", headers=world.fin)
    assert detail.json()["data"]["destination"] == DESTINATION
    found = world.client.get(
        f"{API}/admin/refunds?status=menunggu_data&business={world.business.id}",
        headers=world.fin,
    ).json()
    assert found["meta"]["total"] == 1


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/admin/refunds"),
        ("get", "/admin/refunds/1"),
        ("post", "/admin/refunds/1/process"),
        ("get", "/admin/payouts"),
        ("get", "/admin/payouts/eligible"),
        ("get", "/admin/disbursements"),
        ("get", "/admin/reconciliations"),
        ("get", "/admin/ledger"),
        ("get", "/admin/ledger-adjustments"),
        ("get", "/admin/export?dataset=ledger"),
    ],
)
def test_finance_endpoints_forbid_users_and_verifiers(world: World, method: str, path: str) -> None:
    verifier = auth(world.engine, make_user(world.engine, Role.VERIFIKATOR))
    for headers in (world.sell, verifier):
        assert world.client.request(method, API + path, headers=headers).status_code == 403


def test_payout_requires_fresh_zero_reconciliation_F9(world: World) -> None:
    world.order()
    code = "RECONCILIATION_REQUIRED"
    assert world.pay_out(100_000, status=409)["error"]["code"] == code
    world.reconcile(110_000)
    assert world.reconcile(100_000)["difference"] == -10_000
    assert world.pay_out(100_000, status=409)["error"]["code"] == code
    world.reconcile(110_000)
    with write_session(world.engine) as session:
        session.execute(update(Reconciliation).values(created_at=now_utc() - timedelta(hours=25)))
    assert world.pay_out(100_000, status=409)["error"]["code"] == code
    with write_session(world.engine) as session:
        assert session.scalar(select(AdminAlert.key)) == "reconciliation_mismatch"


def test_payout_blocked_by_manual_and_automatic_hold_F13(world: World) -> None:
    world.order()
    world.reconcile(110_000)
    base = f"/admin/businesses/{world.business.id}"
    held = world.post(f"{base}/hold", {"reason": "Transaksi mencurigakan"})["data"]
    assert held["manual_hold_at"]
    assert world.pay_out(100_000, status=409)["error"]["code"] == "PAYOUT_HELD"
    until = now_utc() + timedelta(hours=72)
    world.edit_business(payout_hold_until=until)
    released = world.post(f"{base}/release-hold", {"reason": "Sudah diperiksa"})["data"]
    assert released["manual_hold_at"] is None
    assert released["payout_hold_until"]  # the automatic hold stays
    assert world.pay_out(100_000, status=409)["error"]["code"] == "PAYOUT_HELD"
    eligible = world.client.get(f"{API}/admin/payouts/eligible", headers=world.fin)
    assert eligible.json()["data"] == []


def test_payout_blocked_by_open_dispute(world: World) -> None:
    world.order()
    paid = world.order(OrderStatus.DIBAYAR)
    with write_session(world.engine) as session:
        state.open_dispute(
            session, session.get_one(Order, paid.id), opened_by=world.buyer.id, reason="Telat"
        )
    world.reconcile(220_000)
    assert world.pay_out(50_000, status=409)["error"]["code"] == "PAYOUT_HELD"
    with write_session(world.engine) as session:
        session.execute(update(Dispute).values(status=DisputeStatus.SELESAI))
    world.pay_out(50_000)


def test_one_payout_in_process_and_failed_reverses_once_F6_F7(world: World) -> None:
    world.order()
    world.reconcile(110_000)
    eligible = world.client.get(f"{API}/admin/payouts/eligible", headers=world.fin).json()
    assert eligible["data"][0]["balance"] == 105_000
    world.pay_out(103_000, status=409)  # amount + fee above balance
    payout = world.pay_out(50_000)["data"]
    assert payout["bank_snapshot"]["bank_account"] == "1234567890"
    assert world.pay_out(50_000, status=200)["data"]["id"] == payout["id"]
    world.pay_out(10_000, status=409)
    assert world.balance(Account.PENJUAL) == 52_500

    path = f"/admin/payouts/{payout['id']}"
    reason = {"reason": "Rekening ditolak bank"}
    assert world.post(f"{path}/failed", reason)["data"]["status"] == "gagal"
    world.post(f"{path}/failed", reason)
    assert world.balance(Account.PENJUAL) == 105_000
    world.post(f"{path}/sent", {"proof_file_id": world.proof()}, 409)
    assert world.reconcile(110_000)["difference"] == 0


def test_payout_sent_rejects_someone_elses_proof(world: World) -> None:
    world.order()
    world.reconcile(110_000)
    payout = world.pay_out(50_000)["data"]
    body = {"proof_file_id": world.proof(world.seller)}
    world.post(f"/admin/payouts/{payout['id']}/sent", body, 422)


def test_seller_balance_ledger_and_payouts(world: World) -> None:
    order = world.order()
    world.reconcile(110_000)
    payout = world.pay_out(50_000)["data"]

    balance = world.client.get(f"{API}/me/balance", headers=world.sell).json()["data"]
    assert balance["balance"] == 52_500
    assert balance["pending_payout"]["amount"] == 50_000
    assert balance["hold"] == {
        "manual": False,
        "manual_reason": None,
        "until": None,
        "open_dispute": False,
    }
    assert balance["payout_bank_fee_estimate"] == 2500

    entries = world.client.get(f"{API}/me/ledger", headers=world.sell).json()
    assert sum(entry["amount"] for entry in entries["data"]) == 52_500
    sale = next(entry for entry in entries["data"] if entry["kind"] == "complete")
    assert (sale["order_id"], sale["order_total"], sale["received"], sale["infaq"]) == (
        order.id,
        110_000,
        110_000,
        5_000,
    )
    none = world.client.get(f"{API}/me/ledger?to=2000-01-01", headers=world.sell).json()
    assert none["meta"]["total"] == 0

    listed = world.client.get(f"{API}/me/payouts?status=diproses", headers=world.sell).json()
    assert [row["id"] for row in listed["data"]] == [payout["id"]]
    assert listed["data"][0]["created_at"].endswith("+07:00")

    other = make_user(world.engine)
    make_business(world.engine, other)
    path = f"{API}/me/payouts/{payout['id']}"
    assert world.client.get(path, headers=world.sell).status_code == 200
    assert world.client.get(path, headers=auth(world.engine, other)).status_code == 404
    assert world.client.get(f"{API}/me/balance", headers=world.buy).status_code == 403
    world.edit_business(status=BusinessStatus.DITANGGUHKAN)
    assert world.client.get(f"{API}/me/balance", headers=world.sell).status_code == 200
    world.edit_business(status=BusinessStatus.DRAF)
    assert world.client.get(f"{API}/me/balance", headers=world.sell).status_code == 403


def test_public_infaq_and_disbursement_F12(world: World) -> None:
    world.order()
    body = {
        "recipient": "LAZ",
        "amount": 6_000,
        "bank_fee": 500,
        "proof_file_id": world.proof(),
        "public_proof_file_id": world.proof(),
    }
    rejected = world.post("/admin/disbursements", body, 422)  # same file is not redacted
    assert "public_proof_file_id" in rejected["error"]["details"]
    body["public_proof_file_id"] = world.proof(content=REDACTED)
    world.post("/admin/disbursements", body, 409)  # more than collected
    body["amount"] = 3_000
    first = world.post("/admin/disbursements", body, 201)["data"]
    assert world.post("/admin/disbursements", body, 200)["data"]["id"] == first["id"]
    world.post("/admin/disbursements", {**body, "amount": 1_000}, 409)

    infaq = world.client.get(f"{API}/infaq").json()["data"]
    assert (infaq["collected"], infaq["disbursed"], infaq["balance"]) == (5_000, 3_000, 2_000)
    assert infaq["disbursement_count"] == 1
    assert world.balance(Account.PLATFORM) == -500
    proof_response = world.client.get(f"{API}/infaq/disbursements/{first['id']}/proof")
    assert proof_response.content == REDACTED
    assert world.client.get(f"{API}/infaq/disbursements/999/proof").status_code == 404


def test_ledger_adjustments_are_validated_and_idempotent(world: World) -> None:
    body = {"account": "platform", "amount": 100_000, "reference": "modal-1", "note": "Modal awal"}
    first = world.post("/admin/ledger-adjustments", body, 201)["data"]
    assert world.post("/admin/ledger-adjustments", body, 200)["data"]["id"] == first["id"]
    world.post("/admin/ledger-adjustments", {**body, "amount": 1}, 409)
    world.post("/admin/ledger-adjustments", {**body, "reference": "x-1", "amount": 0}, 422)
    seller = {**body, "reference": "x-2", "account": "penjual"}
    world.post("/admin/ledger-adjustments", seller, 422)
    world.post("/admin/ledger-adjustments", {**seller, "business_id": 999}, 404)
    world.post("/admin/ledger-adjustments", {**seller, "business_id": world.business.id}, 201)

    listed = world.client.get(f"{API}/admin/ledger-adjustments", headers=world.fin).json()
    assert listed["meta"]["total"] == 2
    platform = world.client.get(f"{API}/admin/ledger?account=platform", headers=world.fin)
    assert platform.json()["meta"]["total"] == 1


def test_export_neutralises_formulas_and_is_audited(world: World) -> None:
    order = world.order()
    note = {"account": "platform", "amount": -5, "reference": "f-1", "note": "=HYPERLINK(1)"}
    world.post("/admin/ledger-adjustments", note, 201)
    response = world.client.get(f"{API}/admin/export?dataset=ledger", headers=world.fin)
    assert response.headers["content-type"].startswith("text/csv")
    assert ",-5," in response.text  # numbers stay numbers
    assert "'=HYPERLINK(1)" in response.text
    orders = world.client.get(f"{API}/admin/export?dataset=orders", headers=world.fin).text
    assert f"{order.id}," in orders
    assert "Jl. Contoh" not in orders
    payouts = world.client.get(f"{API}/admin/export?dataset=payouts", headers=world.fin)
    assert payouts.text.startswith("id,created_at,business_id")
    with write_session(world.engine) as session:
        actions = session.scalars(select(AuditLog.target).where(AuditLog.action == "export")).all()
    assert sorted(actions) == ["ledger", "orders", "payouts"]


def test_job_alerts_refunds_older_than_five_working_days(world: World) -> None:
    order = world.order()
    with write_session(world.engine) as session:
        payment = session.get_one(Payment, order.paid_payment_id)
        refund = ledger.open_refund(session, payment, RefundFault.SELLER)
    alert_overdue_refunds(world.engine, world.settings)
    with write_session(world.engine) as session:
        assert session.scalar(select(AdminAlert.id)) is None
        session.execute(update(Refund).values(created_at=now_utc() - timedelta(days=14)))
    alert_overdue_refunds(world.engine, world.settings)
    with write_session(world.engine) as session:
        assert session.scalars(select(AdminAlert.key)).all() == [f"refund_overdue:{refund.id}"]
