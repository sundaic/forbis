import io
import re
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.business import jobs
from app.core import legal
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import Account, BusinessStatus, OrderStatus, Party, Role
from app.core.time import now_utc
from app.ledger import service as ledger
from app.models import (
    AdminAlert,
    AuditLog,
    Business,
    Dispute,
    EmailOutbox,
    Order,
    SellerIdentity,
    StoredFile,
    User,
)

from .factories import (
    auth,
    make_business,
    make_category,
    make_order,
    make_paid_order,
    make_product,
    make_user,
    publish_agreement,
    sign_agreement,
)

API = "/api/v1"
NIK = "3273010101900001"
CHECKLIST = ["infaq", "pencairan", "terlarang", "sanksi"]
Mailbox = list[tuple[str, str, str]]
Headers = dict[str, str]


def png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), "white").save(buffer, "PNG")
    return buffer.getvalue()


def upload(client: TestClient, headers: Headers, kind: str, data: bytes | None = None) -> int:
    response = client.post(
        f"{API}/files",
        headers=headers,
        data={"kind": kind},
        files={"file": ("x", data or png())},
    )
    assert response.status_code == 201, response.text
    return int(response.json()["data"]["file_id"])


def otp(client: TestClient, headers: Headers, purpose: str, mailbox: Mailbox) -> str:
    response = client.post(f"{API}/me/otp", headers=headers, json={"purpose": purpose})
    assert response.status_code == 200, response.text
    found = re.search(r"Kode Anda: (\d{6})", mailbox[-1][2])
    assert found
    return found.group(1)


def identity_body(client: TestClient, headers: Headers, **values: Any) -> dict[str, Any]:
    return {
        "legal_name": "Ahmad Fauzi",
        "nik": NIK,
        "birth_place": "Bandung",
        "birth_date": "1990-01-01",
        "address": "Jl. Pesantren No. 1, Bandung",
        "ktp_file_id": upload(client, headers, "ktp"),
        "selfie_file_id": upload(client, headers, "selfie"),
        **values,
    }


def fill(
    client: TestClient,
    headers: Headers,
    engine: Engine,
    name: str = "Kripik Barokah",
    **identity: Any,
) -> None:
    category = make_category(engine)
    steps = {
        "identity": identity_body(client, headers, **identity),
        "alumni": {
            "pesantren": "Al-Falah",
            "batch_year": 2010,
            "reference_name": "Ustadz Ali",
            "reference_phone": "081234567890",
        },
        "business": {
            "name": name,
            "category_id": category.id,
            "description": "Keripik singkong rumahan yang halal.",
            "city": "Bandung",
            "whatsapp": "081234567890",
        },
        "bank": {"bank_name": "BSI", "bank_account": "7123456789", "bank_holder": "Ahmad Fauzi"},
    }
    for step, body in steps.items():
        response = client.put(f"{API}/me/business/application/{step}", headers=headers, json=body)
        assert response.status_code == 200, response.text


def submit(client: TestClient, headers: Headers, settings: Settings) -> Any:
    versions = legal.current_versions(settings)
    return client.post(
        f"{API}/me/business/application/submit",
        headers=headers,
        json={
            "declarations": True,
            "terms_version": versions["terms"],
            "privacy_version": versions["privacy"],
        },
    )


def outbox(engine: Engine, template: str) -> list[EmailOutbox]:
    with Session(engine) as session:
        return list(session.scalars(select(EmailOutbox).where(EmailOutbox.template == template)))


def set_business(engine: Engine, business_id: int, **values: Any) -> None:
    with write_session(engine) as session:
        row = session.get_one(Business, business_id)
        for key, value in values.items():
            setattr(row, key, value)


def load(engine: Engine, model: Any, key: int) -> Any:
    with Session(engine) as session:
        return session.get(model, key)


class Parties:
    def __init__(self, engine: Engine) -> None:
        self.seller = make_user(engine)
        self.verifier = make_user(engine, Role.VERIFIKATOR)
        self.boss = make_user(engine, Role.SUPERADMIN)
        self.s = auth(engine, self.seller)
        self.v = auth(engine, self.verifier)
        self.b = auth(engine, self.boss)


@pytest.fixture
def p(engine: Engine) -> Parties:
    return Parties(engine)


def test_full_flow_draft_to_active_and_stamped_copy(
    client: TestClient, engine: Engine, settings: Settings, mailbox: Mailbox, p: Parties
) -> None:
    version = publish_agreement(engine)
    assert client.get(f"{API}/me/business/application", headers=p.s).status_code == 404
    fill(client, p.s, engine)

    own = client.get(f"{API}/me/business/application", headers=p.s).json()["data"]
    assert own["status"] == "draf"
    assert own["identity"]["nik_masked"] == "************0001"
    assert NIK not in str(own)

    sent = submit(client, p.s, settings)
    assert sent.status_code == 200, sent.text
    assert sent.json()["data"]["status"] == "menunggu_review"
    assert sent.json()["data"]["nib_deadline_at"].endswith("+07:00")
    assert submit(client, p.s, settings).status_code == 200  # retry is harmless
    locked = client.put(
        f"{API}/me/business/application/bank",
        headers=p.s,
        json={"bank_name": "BSI", "bank_account": "99999999", "bank_holder": "Orang Lain"},
    )
    assert locked.status_code == 403

    listed = client.get(f"{API}/admin/businesses?status=menunggu_review", headers=p.v).json()
    business_id = listed["data"][0]["id"]
    assert listed["meta"]["total"] == 1
    base = f"{API}/admin/businesses/{business_id}"
    detail = client.get(base, headers=p.v).json()["data"]
    assert detail["slug"] == "kripik-barokah"
    assert "nik" not in str(detail).lower()

    identity = client.get(f"{base}/identity", headers=p.v)
    assert identity.json()["data"]["nik"] == NIK
    assert identity.headers["cache-control"] == "private, no-store"
    ktp = client.get(f"{base}/identity/files/ktp", headers=p.v)
    assert ktp.status_code == 200 and "no-store" in ktp.headers["cache-control"]
    with Session(engine) as session:
        actions = set(session.scalars(select(AuditLog.action)))
    assert {"identity.viewed", "identity.ktp_viewed"} <= actions

    approved = client.post(f"{base}/approve", headers=p.v, json={"alumni_verified": True})
    assert approved.json()["data"]["status"] == "menunggu_ttd"
    assert client.post(f"{base}/approve", headers=p.v, json={"alumni_verified": True}).is_success

    agreement = client.get(f"{API}/me/business/agreement", headers=p.s).json()["data"]
    assert f"FRB/1.0/{business_id}" in agreement["content_html"]
    assert agreement["download_url"].endswith("/api/v1/me/business/agreement/file")

    countersign = {"version_id": version.id, "signed_name": "Direktur", "otp_code": "000000"}
    early = client.post(f"{base}/countersign", headers=p.b, json=countersign)
    assert early.status_code == 409  # seller has not signed

    code = otp(client, p.s, "agreement_sign", mailbox)
    sign = {
        "version_id": version.id,
        "signed_name": "Ahmad Fauzi \u201cBarokah\u201d \u2014 \u0639",
        "checklist": CHECKLIST,
        "otp_code": code,
    }
    partial = client.post(
        f"{API}/me/business/agreement/sign",
        headers=p.s,
        json={**sign, "checklist": CHECKLIST[:3] + ["infaq"]},
    )
    assert partial.status_code == 422
    wrong = client.post(
        f"{API}/me/business/agreement/sign",
        headers=p.s,
        json={**sign, "otp_code": "000000" if code != "000000" else "000001"},
    )
    assert wrong.status_code == 401
    signed = client.post(f"{API}/me/business/agreement/sign", headers=p.s, json=sign)
    assert signed.status_code == 200, signed.text
    assert [s["party"] for s in signed.json()["data"]["signatures"]] == ["seller"]
    assert client.post(f"{API}/me/business/agreement/sign", headers=p.s, json=sign).is_success

    countersign["otp_code"] = otp(client, p.b, "agreement_sign", mailbox)
    active = client.post(f"{base}/countersign", headers=p.b, json=countersign)
    assert active.status_code == 200, active.text
    assert active.json()["data"]["status"] == "aktif"
    assert client.post(f"{base}/countersign", headers=p.b, json=countersign).is_success

    pdf = client.get(f"{API}/me/business/agreement/file", headers=p.s)
    assert pdf.content.startswith(b"%PDF")
    assert pdf.headers["cache-control"] == "private, no-store"

    stamped = b"%PDF-1.4 bermeterai"
    file_id = upload(client, p.b, "bukti", stamped)
    document = client.post(
        f"{API}/admin/agreements/{version.id}/businesses/{business_id}/document",
        headers=p.b,
        json={"file_id": file_id},
    )
    assert document.status_code == 200, document.text
    assert client.get(f"{API}/me/business/agreement/file", headers=p.s).content == stamped

    summary = client.get(f"{API}/admin/agreements", headers=p.b).json()["data"][0]
    assert (summary["seller_signed"], summary["countersigned"]) == (1, 1)
    full = client.get(f"{API}/admin/agreements/{version.id}", headers=p.b).json()["data"]
    assert full["businesses"][0]["document_file_id"] == file_id

    mine = client.get(f"{API}/me/business", headers=p.s).json()["data"]
    assert mine["alumni_verified"] is True and mine["bank"]["bank_account"] == "7123456789"
    assert client.delete(f"{API}/me/business/application", headers=p.s).status_code == 403


def test_access_control(client: TestClient, engine: Engine, p: Parties) -> None:
    business = make_business(engine, p.seller)
    stranger = auth(engine, make_user(engine))
    finance = auth(engine, make_user(engine, Role.KEUANGAN))
    base = f"{API}/admin/businesses/{business.id}"
    for headers in (p.s, finance):
        assert client.get(base, headers=headers).status_code == 403
        assert client.get(f"{base}/identity", headers=headers).status_code == 403
    for path in ("/admin/users", "/admin/agreements"):
        assert client.get(API + path, headers=p.v).status_code == 403
    assert client.post(f"{base}/terminate", headers=p.v, json={"reason": "uji"}).status_code == 403
    assert client.get(f"{API}/admin/businesses/999", headers=p.v).status_code == 404
    assert client.get(f"{API}/me/business", headers=stranger).status_code == 403
    assert client.get(f"{API}/me/business/application", headers=stranger).status_code == 404
    assert client.get(f"{API}/me/business").status_code == 401
    blocked = client.put(
        f"{API}/me/business/application/bank",
        headers=p.v,
        json={"bank_name": "BSI", "bank_account": "99999999", "bank_holder": "Admin"},
    )
    assert blocked.status_code == 403


def test_identity_rules_U10_duplicate_nik_and_age_and_foreign_file(
    client: TestClient, engine: Engine, p: Parties
) -> None:
    url = f"{API}/me/business/application/identity"
    assert client.put(url, headers=p.s, json=identity_body(client, p.s)).status_code == 200

    other = auth(engine, make_user(engine))
    body = identity_body(client, other)
    duplicate = client.put(url, headers=other, json=body)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "NIK_ALREADY_REGISTERED"
    with Session(engine) as session:
        assert session.scalar(select(AdminAlert.key).where(AdminAlert.key.like("nik_dup%")))
        assert len(session.scalars(select(Business)).all()) == 1  # no draft left behind
        identity = session.scalars(select(SellerIdentity)).one()
        assert identity.nik_encrypted and NIK not in identity.nik_encrypted

    minor = (date.today() - timedelta(days=17 * 365)).isoformat()
    young = client.put(url, headers=other, json={**body, "nik": "1" * 16, "birth_date": minor})
    assert young.status_code == 422
    stolen = identity_body(client, p.s)
    foreign = client.put(url, headers=other, json={**stolen, "nik": "2" * 16})
    assert foreign.status_code == 422


def test_review_outcomes_U9_U1_U2_and_delete(
    client: TestClient, engine: Engine, settings: Settings, p: Parties
) -> None:
    make_business(engine, make_user(engine), slug="kripik-barokah", name="Kripik Barokah")
    incomplete = client.put(
        f"{API}/me/business/application/bank",
        headers=p.s,
        json={"bank_name": "BSI", "bank_account": "7123456789", "bank_holder": "Ahmad"},
    )
    assert incomplete.status_code == 200
    missing = submit(client, p.s, settings)
    assert missing.status_code == 422 and "identity" in missing.json()["error"]["details"]

    fill(client, p.s, engine)
    assert submit(client, p.s, settings).status_code == 200
    with Session(engine) as session:
        business = session.scalars(select(Business).where(Business.owner_id == p.seller.id)).one()
    assert business.slug == "kripik-barokah-2"
    base = f"{API}/admin/businesses/{business.id}"

    revised = client.post(
        f"{base}/revise", headers=p.v, json={"notes": {"identity": "Foto KTP buram"}}
    )
    assert revised.json()["data"]["status"] == "perlu_perbaikan"
    own = client.get(f"{API}/me/business/application", headers=p.s).json()["data"]
    assert own["review_notes"] == {"identity": "Foto KTP buram"}
    assert own["identity"]["legal_name"] == "Ahmad Fauzi"
    assert submit(client, p.s, settings).status_code == 200

    rejected = client.post(f"{base}/reject", headers=p.v, json={"reason": "Alumni tidak cocok"})
    assert rejected.json()["data"]["status"] == "ditolak"
    assert (
        client.post(f"{base}/approve", headers=p.v, json={"alumni_verified": True}).status_code
        == 409
    )

    again = client.put(
        f"{API}/me/business/application/bank",
        headers=p.s,
        json={"bank_name": "BSI", "bank_account": "7123456789", "bank_holder": "Ahmad"},
    )
    assert again.json()["data"]["status"] == "draf"

    assert client.delete(f"{API}/me/business/application", headers=p.s).status_code == 200
    assert load(engine, Business, business.id) is None
    with Session(engine) as session:
        assert (
            session.scalar(select(StoredFile.id).where(StoredFile.owner_id == p.seller.id)) is None
        )
    assert not list(settings.private_dir.rglob("*.enc"))


def test_agreement_version_changed_U13_and_U12_resign(
    client: TestClient, engine: Engine, mailbox: Mailbox, p: Parties
) -> None:
    old = publish_agreement(engine, "1.0", published_at=now_utc() - timedelta(days=2))
    business = make_business(engine, p.seller)
    sign_agreement(engine, old, business, p.seller)
    new = publish_agreement(engine, "2.0", deadline_at=now_utc() + timedelta(days=20))
    body = {
        "version_id": old.id,
        "signed_name": "Ahmad",
        "checklist": CHECKLIST,
        "otp_code": "1234",
    }
    stale = client.post(f"{API}/me/business/agreement/sign", headers=p.s, json=body)
    assert stale.json()["error"]["code"] == "AGREEMENT_VERSION_CHANGED"
    previous = client.get(f"{API}/me/business/agreement/file?version_id={old.id}", headers=p.s)
    assert previous.status_code == 200
    dashboard = client.get(f"{API}/me/business/dashboard", headers=p.s).json()["data"]
    assert "agreement_pending" in {a["code"] for a in dashboard["actions"]}

    jobs.remind_agreement(engine, client.app.state.settings)  # type: ignore[attr-defined]
    jobs.remind_agreement(engine, client.app.state.settings)  # type: ignore[attr-defined]
    assert len(outbox(engine, f"agreement_{new.id}")) == 1

    body = {**body, "version_id": new.id, "otp_code": otp(client, p.s, "agreement_sign", mailbox)}
    assert client.post(f"{API}/me/business/agreement/sign", headers=p.s, json=body).is_success


def test_suspension_U7_cancels_unpaid_and_disputes_paid(
    client: TestClient, engine: Engine, p: Parties
) -> None:
    business = make_business(engine, p.seller)
    product = make_product(engine, business)
    buyer = make_user(engine)
    unpaid = make_order(engine, buyer, business, product, OrderStatus.MENUNGGU_BAYAR)
    paid, _ = make_paid_order(engine, buyer, business, product)
    base = f"{API}/admin/businesses/{business.id}"

    response = client.post(f"{base}/suspend", headers=p.v, json={"reason": "Laporan penipuan"})

    assert response.json()["data"]["status"] == "ditangguhkan"
    assert load(engine, Order, unpaid.id).status == OrderStatus.BATAL
    assert load(engine, Order, paid.id).status == OrderStatus.KOMPLAIN
    with Session(engine) as session:
        assert session.scalars(select(Dispute)).one().order_id == paid.id
        assert ledger.balance(session, Account.TITIPAN) == 110_000
        assert ledger.balance(session, Account.PENJUAL, business.id) == 0
    assert client.post(f"{base}/suspend", headers=p.v, json={"reason": "lagi"}).status_code == 200
    read_only = client.patch(f"{API}/me/business", headers=p.s, json={"is_open": False})
    assert read_only.status_code == 403
    resumed = client.post(f"{base}/unsuspend", headers=p.v, json={"reason": "Sudah jelas"})
    assert resumed.json()["data"]["status"] == "aktif"


def test_close_U8_blocked_by_balance_and_termination_finalizes_when_clear(
    client: TestClient, engine: Engine, settings: Settings, p: Parties
) -> None:
    business = make_business(engine, p.seller)
    product = make_product(engine, business)
    make_paid_order(engine, make_user(engine), business, product, OrderStatus.SELESAI)

    blocked = client.post(f"{API}/me/business/close", headers=p.s)
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "ACCOUNT_HAS_OBLIGATIONS"

    base = f"{API}/admin/businesses/{business.id}"
    pending = client.post(f"{base}/terminate", headers=p.b, json={"reason": "Pelanggaran berat"})
    assert pending.json()["data"]["status"] == "ditangguhkan"
    assert client.post(f"{base}/unsuspend", headers=p.v, json={"reason": "uji"}).status_code == 409

    jobs.finalize_terminations(engine, settings)
    assert load(engine, Business, business.id).status == BusinessStatus.DITANGGUHKAN
    with write_session(engine) as session:
        owed = ledger.balance(session, Account.PENJUAL, business.id)
        assert owed == 105_000
        ledger.adjustment(session, "uji", Account.PENJUAL, -owed, "pelunasan", business.id)
    jobs.finalize_terminations(engine, settings)
    assert load(engine, Business, business.id).status == BusinessStatus.BERAKHIR


def test_close_clean_business(client: TestClient, engine: Engine, p: Parties) -> None:
    make_business(engine, p.seller)
    first = client.post(f"{API}/me/business/close", headers=p.s)
    assert first.json()["data"]["status"] == "berakhir"
    assert client.post(f"{API}/me/business/close", headers=p.s).status_code == 200


def test_bank_change_U5_needs_otp_holds_payouts_and_keeps_history(
    client: TestClient, engine: Engine, mailbox: Mailbox, p: Parties
) -> None:
    business = make_business(engine, p.seller)
    body = {"bank_name": "Muamalat", "bank_account": "5550001111", "bank_holder": "Ahmad"}
    url = f"{API}/me/business/bank"
    assert client.patch(url, headers=p.s, json={**body, "otp_code": "000000"}).status_code == 401
    assert load(engine, Business, business.id).bank_name == "BSI"

    body["otp_code"] = otp(client, p.s, "bank_change", mailbox)
    changed = client.patch(url, headers=p.s, json=body)

    assert changed.status_code == 200, changed.text
    assert changed.json()["data"]["payout_hold_until"]
    assert client.patch(url, headers=p.s, json=body).status_code == 200  # retry
    history = client.get(f"{url}/history", headers=p.s).json()
    assert history["meta"]["total"] == 1
    assert history["data"][0]["old_bank_name"] == "BSI"
    assert outbox(engine, "bank_changed")[0].to == p.seller.email


def test_profile_patch_clears_verification_and_keeps_nib_deadline(
    client: TestClient, engine: Engine, p: Parties
) -> None:
    business = make_business(engine, p.seller, halal_cert_no="ID-12345", submitted_at=now_utc())
    base = f"{API}/admin/businesses/{business.id}"
    assert client.post(f"{base}/verify-nib", headers=p.v).json()["data"]["nib_verified_at"]
    halal = client.post(f"{base}/verify-halal", headers=p.v, json={"verified": True})
    assert halal.json()["data"]["halal_verified_at"]

    patched = client.patch(
        f"{API}/me/business", headers=p.s, json={"nib": None, "halal_cert_no": "ID-99999"}
    ).json()["data"]
    assert patched["nib_verified_at"] is None and patched["halal_verified_at"] is None
    assert patched["nib_deadline_at"] is not None
    assert client.patch(f"{API}/me/business", headers=p.s, json={"name": None}).status_code == 422

    corrected = client.patch(base, headers=p.v, json={"name": "Nama Baru", "reason": "Salah tulis"})
    assert corrected.json()["data"]["name"] == "Nama Baru"


def test_admin_identity_correction_after_active(
    client: TestClient, engine: Engine, p: Parties
) -> None:
    business = make_business(engine, p.seller)
    with write_session(engine) as session:
        session.add(SellerIdentity(business_id=business.id, legal_name="Lama"))
    url = f"{API}/admin/businesses/{business.id}/identity"
    response = client.patch(url, headers=p.v, json={"nik": NIK, "reason": "Salah ketik"})
    assert response.json()["data"]["nik"] == NIK
    with Session(engine) as session:
        entry = session.scalars(
            select(AuditLog).where(AuditLog.action == "identity.corrected")
        ).one()
    assert NIK not in str(entry.detail)


def test_draft_and_nib_reminders_once_U11_U15(
    engine: Engine, settings: Settings, p: Parties
) -> None:
    make_business(engine, p.seller, BusinessStatus.DRAF, created_at=now_utc() - timedelta(hours=25))
    partner = make_business(
        engine, make_user(engine), nib=None, nib_deadline_at=now_utc() + timedelta(days=20)
    )
    for _ in range(2):
        jobs.remind_drafts(engine, settings)
        jobs.remind_nib(engine, settings)
    assert len(outbox(engine, "draft_reminder")) == 1
    assert len(outbox(engine, "nib")) == 1
    set_business(engine, partner.id, nib_deadline_at=now_utc() + timedelta(days=5))
    jobs.remind_nib(engine, settings)
    jobs.remind_nib(engine, settings)
    assert len(outbox(engine, "nib")) == 2


def test_identity_retention_U14(
    client: TestClient, engine: Engine, settings: Settings, p: Parties
) -> None:
    fill(client, p.s, engine)
    with Session(engine) as session:
        applicant = session.scalars(select(Business)).one()
    partner_user = make_user(engine)
    ended = make_business(engine, partner_user, BusinessStatus.BERAKHIR)
    sign_agreement(engine, publish_agreement(engine), ended, p.boss, Party.FORBIS)
    with write_session(engine) as session:
        session.add(SellerIdentity(business_id=ended.id, legal_name="Mitra Lama"))

    old = now_utc() - timedelta(days=100)
    jobs.purge_identities(engine, settings)
    with Session(engine) as session:
        assert len(session.scalars(select(SellerIdentity)).all()) == 2
    with write_session(engine) as session:
        for row in session.scalars(select(Business)):
            row.updated_at = old
        for identity in session.scalars(select(SellerIdentity)):
            identity.updated_at = old
    jobs.purge_identities(engine, settings)

    with Session(engine) as session:
        left = session.scalars(select(SellerIdentity)).one()
    assert left.business_id == ended.id  # former partners are kept 5 years
    assert load(engine, Business, applicant.id) is not None
    assert not list(settings.private_dir.rglob("*.enc"))

    set_business(engine, ended.id, ended_at=now_utc() - timedelta(days=6 * 365), updated_at=old)
    with write_session(engine) as session:
        session.scalars(select(SellerIdentity)).one().updated_at = old
    jobs.purge_identities(engine, settings)
    with Session(engine) as session:
        assert session.scalar(select(SellerIdentity.id)) is None


def test_user_management(client: TestClient, engine: Engine, p: Parties) -> None:
    users = f"{API}/admin/users"
    mine = f"{users}/{p.boss.id}"
    last = client.patch(f"{mine}/role", headers=p.b, json={"role": "user", "reason": "uji"})
    assert last.json()["error"]["code"] == "LAST_SUPERADMIN"
    assert client.post(f"{mine}/disable", headers=p.b, json={"reason": "uji"}).status_code == 409

    new = {"name": "Admin Dua", "email": "Dua@Forbis.test", "phone": "0812345678901"}
    assert client.post(users, headers=p.b, json={**new, "role": "user"}).status_code == 422
    created = client.post(users, headers=p.b, json={**new, "role": "superadmin"})
    assert created.status_code == 201, created.text
    assert created.json()["data"]["email"] == "dua@forbis.test"
    assert client.post(users, headers=p.b, json={**new, "role": "keuangan"}).status_code == 409
    own = client.patch(f"{mine}/role", headers=p.b, json={"role": "user", "reason": "uji"})
    assert own.status_code == 403

    verifier = f"{users}/{p.verifier.id}"
    changed = client.patch(
        f"{verifier}/role", headers=p.b, json={"role": "keuangan", "reason": "rotasi"}
    )
    assert changed.json()["data"]["role"] == "keuangan"
    assert client.get(f"{API}/me", headers=p.v).status_code == 401  # sessions revoked

    found = client.get(f"{users}?role=user&q={p.seller.email}", headers=p.b).json()
    assert [u["id"] for u in found["data"]] == [p.seller.id]
    target = f"{users}/{p.seller.id}"
    patched = client.patch(target, headers=p.b, json={"name": "Nama Benar", "reason": "salah"})
    assert patched.json()["data"]["name"] == "Nama Benar"
    off = client.post(f"{target}/disable", headers=p.b, json={"reason": "uji"})
    assert off.json()["data"]["disabled_at"]
    assert client.get(f"{users}?disabled=true", headers=p.b).json()["meta"]["total"] == 1
    on = client.post(f"{target}/enable", headers=p.b, json={"reason": "uji"})
    assert on.json()["data"]["disabled_at"] is None
    auth(engine, load(engine, User, p.seller.id))
    revoked = client.post(f"{target}/revoke-sessions", headers=p.b, json={"reason": "uji"})
    assert revoked.json()["data"]["active_sessions"] == 0


def test_change_email_A10_holds_payouts(client: TestClient, engine: Engine, p: Parties) -> None:
    business = make_business(engine, p.seller)
    target = f"{API}/admin/users/{p.seller.id}"
    response = client.post(
        f"{target}/change-email",
        headers=p.b,
        json={"new_email": "baru@forbis.test", "reason": "Email lama hilang"},
    )
    assert response.json()["data"]["email"] == "baru@forbis.test"
    assert load(engine, Business, business.id).payout_hold_until is not None
    assert client.get(f"{API}/me", headers=p.s).status_code == 401
    assert {m.to for m in outbox(engine, "email_changed")} == {p.seller.email, "baru@forbis.test"}


def test_anonymize_A6(client: TestClient, engine: Engine, p: Parties) -> None:
    business = make_business(engine, p.seller)
    url = f"{API}/admin/users/{p.seller.id}/anonymize"
    refused = client.post(url, headers=p.b, json={"reason": "permintaan"})
    assert refused.json()["error"]["code"] == "ACCOUNT_HAS_OBLIGATIONS"
    set_business(engine, business.id, status=BusinessStatus.BERAKHIR)
    done = client.post(url, headers=p.b, json={"reason": "permintaan"})
    assert done.json()["data"]["email"] == f"deleted+{p.seller.id}@invalid"
    assert client.post(url, headers=p.b, json={"reason": "permintaan"}).status_code == 200
