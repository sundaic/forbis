import io
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.core import app_settings, crypto
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import Account, OrderStatus, Role
from app.core.time import WIB, add_working_days_wib, now_utc
from app.ledger import service as ledger
from app.models import (
    AdminAlert,
    AuditLog,
    Dispute,
    EmailOutbox,
    Order,
    Refund,
    SellerIdentity,
    Ticket,
)
from app.order import state
from app.support.jobs import alert_ticket_deadlines, alert_unanswered_disputes
from app.support.schemas import SettingsOut, SettingsPatch
from tests.factories import (
    auth,
    make_business,
    make_category,
    make_order,
    make_paid_order,
    make_product,
    make_user,
)


class World:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.buyer = make_user(engine)
        self.seller = make_user(engine)
        self.stranger = make_user(engine)
        self.verifier = make_user(engine, Role.VERIFIKATOR)
        self.finance = make_user(engine, Role.KEUANGAN)
        self.root = make_user(engine, Role.SUPERADMIN)
        self.business = make_business(engine, self.seller)
        self.product = make_product(engine, self.business, make_category(engine))
        self.as_buyer = auth(engine, self.buyer)
        self.as_seller = auth(engine, self.seller)
        self.as_stranger = auth(engine, self.stranger)
        self.as_verifier = auth(engine, self.verifier)
        self.as_finance = auth(engine, self.finance)
        self.as_root = auth(engine, self.root)

    def disputed(
        self, source: OrderStatus = OrderStatus.DIKIRIM, opener: int | None = None
    ) -> tuple[int, int]:
        order, _ = make_paid_order(self.engine, self.buyer, self.business, self.product, source)
        with write_session(self.engine) as session:
            dispute = state.open_dispute(
                session,
                session.get_one(Order, order.id),
                opened_by=opener or self.buyer.id,
                reason="Barang rusak",
            )
        return order.id, dispute.id


@pytest.fixture
def world(engine: Engine) -> World:
    return World(engine)


def upload(client: TestClient, headers: dict[str, str]) -> int:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buffer, "PNG")
    response = client.post(
        "/api/v1/files",
        headers=headers,
        data={"kind": "lampiran"},
        files={"file": ("a.png", buffer.getvalue(), "image/png")},
    )
    assert response.status_code == 201
    return int(response.json()["data"]["file_id"])


def data(response: Any, status: int = 200) -> Any:
    assert response.status_code == status, response.text
    return response.json()["data"]


# Disputes


def test_dispute_thread_visible_to_parties_only(client: TestClient, world: World) -> None:
    order_id, _ = world.disputed()
    url = f"/api/v1/orders/{order_id}/dispute"
    file_id = upload(client, world.as_buyer)

    sent = client.post(
        f"{url}/messages", headers=world.as_buyer, json={"body": "Foto", "file_id": file_id}
    )
    assert data(sent, 201)["author_role"] == "pembeli"
    data(client.post(f"{url}/messages", headers=world.as_seller, json={"body": "Cek"}), 201)
    data(client.post(f"{url}/messages", headers=world.as_verifier, json={"body": "Ok"}), 201)

    thread = data(client.get(f"{url}/messages", headers=world.as_seller))
    assert [m["author_role"] for m in thread] == ["pembeli", "penjual", "admin"]
    assert [m["mine"] for m in thread] == [False, True, False]
    assert client.get(f"/api/v1/files/{file_id}", headers=world.as_seller).status_code == 200
    assert data(client.get(url, headers=world.as_buyer))["status"] == "terbuka"

    assert client.get(url, headers=world.as_stranger).status_code == 404
    assert client.get(f"{url}/messages", headers=world.as_stranger).status_code == 404
    post = client.post(f"{url}/messages", headers=world.as_stranger, json={"body": "x"})
    assert post.status_code == 404
    assert client.get(url, headers=world.as_finance).status_code == 403
    others_file = client.post(
        f"{url}/messages", headers=world.as_seller, json={"body": "x", "file_id": file_id}
    )
    assert others_file.status_code == 422


def test_order_without_dispute_is_404(client: TestClient, world: World) -> None:
    order = make_order(world.engine, world.buyer, world.business, world.product)
    response = client.get(f"/api/v1/orders/{order.id}/dispute", headers=world.as_buyer)
    assert response.status_code == 404


def test_decide_refund_creates_refund_row_f3(client: TestClient, world: World) -> None:
    order_id, dispute_id = world.disputed()
    url = f"/api/v1/admin/disputes/{dispute_id}/decide"
    body = {"resolution": "refund", "fault": "seller", "reason": "Barang tidak sesuai"}

    assert client.post(url, headers=world.as_finance, json=body).status_code == 403
    assert client.post(url, headers=world.as_buyer, json=body).status_code == 403
    missing_fault = {"resolution": "refund", "reason": "abc"}
    assert client.post(url, headers=world.as_verifier, json=missing_fault).status_code == 422

    result = data(client.post(url, headers=world.as_verifier, json=body))
    assert (result["status"], result["order_status"]) == ("selesai", "direfund")
    assert data(client.post(url, headers=world.as_verifier, json=body))["status"] == "selesai"
    other = {"resolution": "lanjut", "reason": "berubah"}
    assert client.post(url, headers=world.as_verifier, json=other).status_code == 409
    assert client.post(url, headers=world.as_root, json=body).status_code == 409

    with Session(world.engine) as session:
        [refund] = session.scalars(select(Refund).where(Refund.order_id == order_id)).all()
        assert (refund.amount, refund.status, refund.fault) == (110_037, "menunggu_data", "seller")
        # Ledger moves only when the refund is sent.
        assert ledger.balance(session, Account.TITIPAN) == 110_000
        assert ledger.balance(session, Account.PENJUAL, world.business.id) == 0
        assert session.scalars(select(AuditLog.action)).all() == ["dispute.decide"]
        assert len(session.scalars(select(EmailOutbox)).all()) == 2
    closed = client.post(
        f"/api/v1/orders/{order_id}/dispute/messages", headers=world.as_buyer, json={"body": "x"}
    )
    assert closed.status_code == 409


@pytest.mark.parametrize("source", [OrderStatus.DIKIRIM, OrderStatus.DIBAYAR])
def test_decide_lanjut_restores_previous_status_f1(
    client: TestClient, world: World, source: OrderStatus
) -> None:
    order_id, dispute_id = world.disputed(source)
    url = f"/api/v1/admin/disputes/{dispute_id}/decide"
    fault = {"resolution": "lanjut", "fault": "seller", "reason": "abc"}
    assert client.post(url, headers=world.as_verifier, json=fault).status_code == 422

    result = data(
        client.post(
            url, headers=world.as_verifier, json={"resolution": "lanjut", "reason": "Sudah sesuai"}
        )
    )
    assert result["order_status"] == source
    with Session(world.engine) as session:
        order = session.get_one(Order, order_id)
        if source == OrderStatus.DIKIRIM:
            assert order.deadline_at is not None
            assert order.deadline_at > now_utc() + timedelta(days=6)
        else:
            assert order.deadline_at is None
        assert session.scalars(select(Refund)).all() == []
        assert ledger.balance(session, Account.TITIPAN) == 110_000


def test_admin_dispute_list_and_detail(client: TestClient, world: World) -> None:
    order_id, dispute_id = world.disputed()
    url = "/api/v1/admin/disputes"
    [row] = data(client.get(url, headers=world.as_verifier, params={"status": "terbuka"}))
    assert (row["order_id"], row["seller_replied"]) == (order_id, False)
    assert data(client.get(url, headers=world.as_verifier, params={"status": "selesai"})) == []
    detail = data(client.get(f"{url}/{dispute_id}", headers=world.as_verifier))
    assert (detail["status_before"], detail["paid_amount"]) == ("dikirim", 110_037)
    assert client.get(f"{url}/999", headers=world.as_verifier).status_code == 404
    assert client.get(url, headers=world.as_seller).status_code == 403


def test_unanswered_dispute_alerts_once_after_three_days_f2(
    world: World, settings: Settings, client: TestClient
) -> None:
    _, fresh = world.disputed()
    order_id, stale = world.disputed()
    _, answered = world.disputed()
    _, by_seller = world.disputed(opener=world.seller.id)
    with Session(world.engine) as session:
        answered_order = session.get_one(Dispute, answered).order_id
    reply = client.post(
        f"/api/v1/orders/{answered_order}/dispute/messages",
        headers=world.as_seller,
        json={"body": "Siap"},
    )
    assert reply.status_code == 201
    with write_session(world.engine) as session:
        for dispute_id in (stale, answered, by_seller):
            session.get_one(Dispute, dispute_id).created_at = now_utc() - timedelta(days=4)

    alert_unanswered_disputes(world.engine, settings)
    with write_session(world.engine) as session:
        [record] = session.scalars(select(AdminAlert)).all()
        assert record.key == f"dispute_no_reply:{stale}"
        record.acknowledged_at = now_utc()
    alert_unanswered_disputes(world.engine, settings)
    with Session(world.engine) as session:
        assert len(session.scalars(select(AdminAlert)).all()) == 1


# Reports


def test_report_lifecycle_k4_o15(client: TestClient, world: World) -> None:
    body = {"target_type": "product", "target_id": world.product.id, "reason": "Tidak halal"}
    created = data(client.post("/api/v1/reports", headers=world.as_buyer, json=body), 201)
    again = data(client.post("/api/v1/reports", headers=world.as_buyer, json=body))
    assert again["id"] == created["id"]
    for target in ("business", "user", "product"):
        missing = {"target_type": target, "target_id": 9999, "reason": "abc"}
        response = client.post("/api/v1/reports", headers=world.as_buyer, json=missing)
        assert response.status_code == 404

    url = "/api/v1/admin/reports"
    assert client.get(url, headers=world.as_buyer).status_code == 403
    assert client.get(url, headers=world.as_finance).status_code == 403
    [row] = data(client.get(url, headers=world.as_verifier, params={"target_type": "product"}))
    assert row["target_label"] == world.product.name

    patch = {"status": "ditindak", "note": "Diturunkan"}
    one = f"{url}/{created['id']}"
    assert data(client.patch(one, headers=world.as_verifier, json=patch))["note"] == "Diturunkan"
    assert data(client.patch(one, headers=world.as_verifier, json=patch))["status"] == "ditindak"
    reopen = client.patch(one, headers=world.as_verifier, json={"status": "ditolak"})
    assert reopen.status_code == 409


def test_report_quota_o15(client: TestClient, world: World) -> None:
    body = {"target_type": "user", "target_id": world.seller.id, "reason": "Order palsu"}
    codes = [
        client.post("/api/v1/reports", headers=world.as_buyer, json=body).status_code
        for _ in range(11)
    ]
    assert codes == [201] + [200] * 9 + [429]


# Tickets


def new_ticket(client: TestClient, headers: dict[str, str], kind: str = "pengaduan") -> Any:
    body = {"kind": kind, "subject": "Tolong", "message": "Isi pesan"}
    return data(client.post("/api/v1/tickets", headers=headers, json=body), 201)


def test_ticket_due_dates_a12_u16(client: TestClient, world: World) -> None:
    today = now_utc().astimezone(WIB).date()
    holidays = [(today + timedelta(days=n)).isoformat() for n in range(1, 4)]
    with write_session(world.engine) as session:
        app_settings.put(session, "holidays", holidays, None)
    before = now_utc()

    privacy = new_ticket(client, world.as_buyer, "data_pribadi")
    objection = new_ticket(client, world.as_seller, "keberatan")
    complaint = new_ticket(client, world.as_buyer, "pengaduan")

    due = datetime.fromisoformat(privacy["resolution_due_at"])
    assert timedelta(hours=72) <= due - before < timedelta(hours=72, minutes=1)
    expected = add_working_days_wib(before, 14, holidays)
    assert datetime.fromisoformat(objection["resolution_due_at"]).astimezone(UTC) == expected
    first = datetime.fromisoformat(complaint["first_response_due_at"]).astimezone(UTC)
    assert first == add_working_days_wib(before, 2, holidays)
    assert datetime.fromisoformat(complaint["resolution_due_at"]).astimezone(UTC) == expected


def test_ticket_conversation_and_admin_flow(client: TestClient, world: World) -> None:
    ticket = new_ticket(client, world.as_buyer)
    mine = f"/api/v1/tickets/{ticket['id']}"
    admin = f"/api/v1/admin/tickets/{ticket['id']}"

    assert client.get(mine, headers=world.as_stranger).status_code == 404
    stranger = client.post(f"{mine}/messages", headers=world.as_stranger, json={"body": "x"})
    assert stranger.status_code == 404
    assert data(client.get("/api/v1/tickets", headers=world.as_stranger)) == []
    assert client.get(admin, headers=world.as_buyer).status_code == 403
    assert client.get(admin, headers=world.as_finance).status_code == 403

    file_id = upload(client, world.as_verifier)
    reply = {"body": "Kami cek", "file_id": file_id}
    data(client.post(f"{admin}/messages", headers=world.as_verifier, json=reply), 201)
    detail = data(client.get(mine, headers=world.as_buyer))
    assert detail["status"] == "diproses"
    assert detail["first_responded_at"] is not None
    assert [m["author_role"] for m in detail["messages"]] == ["pengguna", "admin"]
    assert client.get(f"/api/v1/files/{file_id}", headers=world.as_buyer).status_code == 200

    waiting = {"status": "menunggu_pengguna", "note": "butuh foto"}
    data(client.patch(admin, headers=world.as_verifier, json=waiting))
    data(client.post(f"{mine}/messages", headers=world.as_buyer, json={"body": "Ini"}), 201)
    assert data(client.get(mine, headers=world.as_buyer))["status"] == "diproses"

    done = {"status": "selesai"}
    assert data(client.patch(admin, headers=world.as_verifier, json=done))["status"] == "selesai"
    assert data(client.patch(admin, headers=world.as_verifier, json=done))["status"] == "selesai"
    back = client.patch(admin, headers=world.as_verifier, json={"status": "diproses"})
    assert back.status_code == 409
    late = client.post(f"{mine}/messages", headers=world.as_buyer, json={"body": "lagi"})
    assert late.status_code == 409
    late = client.post(f"{admin}/messages", headers=world.as_verifier, json={"body": "lagi"})
    assert late.status_code == 409


def test_overdue_filter_and_deadline_alerts_u16(
    client: TestClient, world: World, settings: Settings
) -> None:
    late = new_ticket(client, world.as_buyer)["id"]
    near = new_ticket(client, world.as_buyer, "keberatan")["id"]
    new_ticket(client, world.as_buyer, "keberatan")
    with write_session(world.engine) as session:
        session.get_one(Ticket, late).first_response_due_at = now_utc() - timedelta(hours=1)
        row = session.get_one(Ticket, near)
        row.first_response_due_at = row.resolution_due_at = now_utc() + timedelta(hours=2)

    url = "/api/v1/admin/tickets"
    [overdue] = data(client.get(url, headers=world.as_verifier, params={"overdue": True}))
    assert (overdue["id"], overdue["overdue"]) == (late, True)
    assert len(data(client.get(url, headers=world.as_verifier, params={"overdue": False}))) == 2
    kinds = data(client.get(url, headers=world.as_verifier, params={"kind": "keberatan"}))
    assert len(kinds) == 2

    alert_ticket_deadlines(world.engine, settings)
    alert_ticket_deadlines(world.engine, settings)
    with Session(world.engine) as session:
        keys = sorted(session.scalars(select(AdminAlert.key)))
    assert [k.split(":")[1:3] for k in keys] == [[str(late), "late"], [str(near), "near"]]


# Data export


def test_data_export_contains_only_own_data_s8_a12(
    client: TestClient, world: World, settings: Settings
) -> None:
    make_paid_order(world.engine, world.buyer, world.business, world.product)
    new_ticket(client, world.as_buyer, "data_pribadi")
    with write_session(world.engine) as session:
        session.add(
            SellerIdentity(
                business_id=world.business.id,
                legal_name="Penjual Asli",
                nik_encrypted=crypto.encrypt_text(settings, "3201234567890001"),
                reference_name="Orang Lain",
                reference_phone="+628999999999",
            )
        )

    mine = data(client.get("/api/v1/me/data-export", headers=world.as_buyer))
    assert mine["profile"]["email"] == world.buyer.email
    assert len(mine["orders"]) == 1 and len(mine["tickets"]) == 1
    assert mine["orders"][0]["items"][0]["name"] == world.product.name
    assert mine["business"] is None

    response = client.get("/api/v1/me/data-export", headers=world.as_seller)
    theirs = data(response)
    assert theirs["orders"] == [] and theirs["tickets"] == []
    assert theirs["business"]["bank_account"] == "1234567890"
    assert theirs["business"]["identity"]["nik_masked"] == "************0001"
    for secret in ("3201234567890001", "Orang Lain", "+628999999999", world.buyer.email):
        assert secret not in response.text
    assert client.get("/api/v1/me/data-export").status_code == 401


# Admin


def test_alerts_list_and_ack(client: TestClient, world: World) -> None:
    with write_session(world.engine) as session:
        record = AdminAlert(key="k", severity="high", message="Pesan")
        session.add(record)
    url = "/api/v1/admin/alerts"
    assert client.get(url, headers=world.as_buyer).status_code == 403
    [row] = data(client.get(url, headers=world.as_finance, params={"acknowledged": False}))
    ack = f"{url}/{row['id']}/ack"
    first = data(client.post(ack, headers=world.as_finance))
    assert (
        first["acknowledged_at"] == data(client.post(ack, headers=world.as_root))["acknowledged_at"]
    )
    assert data(client.get(url, headers=world.as_finance, params={"acknowledged": False})) == []
    assert client.post(f"{url}/999/ack", headers=world.as_finance).status_code == 404


def test_dashboard_counts_follow_role(client: TestClient, world: World) -> None:
    world.disputed()
    url = "/api/v1/admin/dashboard"
    verifier = data(client.get(url, headers=world.as_verifier))
    assert (verifier["disputes_open"], verifier["refunds_open"]) == (1, None)
    finance = data(client.get(url, headers=world.as_finance))
    assert (finance["disputes_open"], finance["refunds_open"]) == (None, 0)
    root = data(client.get(url, headers=world.as_root))
    assert (root["disputes_open"], root["businesses_countersign"]) == (1, 0)
    assert client.get(url, headers=world.as_buyer).status_code == 403


def test_settings_patch_validates_and_audits(client: TestClient, world: World) -> None:
    url = "/api/v1/admin/settings"
    keys = set(app_settings.DEFAULTS)
    assert set(SettingsPatch.model_fields) == keys == set(SettingsOut.model_fields)
    assert client.get(url, headers=world.as_verifier).status_code == 403
    assert data(client.get(url, headers=world.as_root)) == app_settings.DEFAULTS

    for bad in (
        {"payments_enabled": "no"},
        {"payments_enabled": None},
        {"unknown": 1},
        {"min_order_amount": 6_000_000},
        {"order_deadline_hours": {"diajukan": 1}},
        {"min_app_version": "v1"},
        {"holidays": ["besok"]},
    ):
        assert client.patch(url, headers=world.as_root, json=bad).status_code == 422, bad

    change = {"payments_enabled": False, "holidays": ["2027-01-01", "2027-01-01"]}
    result = data(client.patch(url, headers=world.as_root, json=change))
    assert (result["payments_enabled"], result["holidays"]) == (False, ["2027-01-01"])
    data(client.patch(url, headers=world.as_root, json=change))

    logs = "/api/v1/admin/audit-logs"
    assert client.get(logs, headers=world.as_verifier).status_code == 403
    today = now_utc().astimezone(WIB).date()
    params: dict[str, str | int] = {
        "actor_id": world.root.id,
        "action": "settings.update",
        "from": today.isoformat(),
        "to": today.isoformat(),
    }
    [entry] = data(client.get(logs, headers=world.as_root, params=params))
    assert entry["detail"]["payments_enabled"] == [True, False]
    params["to"] = (today - timedelta(days=1)).isoformat()
    assert data(client.get(logs, headers=world.as_root, params=params)) == []
