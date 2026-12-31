"""The whole business journey through the public API, with no factories for domain data.

Buyer and seller sign up, the partner is verified and signs, a product is sold and paid through a
fake provider, the money is paid out and the infaq disbursed, and the books end at exactly zero.
"""

import hashlib
import hmac
import io
import json
import re
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx2
import pyotp
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app import cli
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import Role
from app.core.legal import current_versions
from app.core.time import WIB, now_utc
from app.jobs import all_jobs, run_job
from app.models import JobState
from app.payment import buatqris

Mailbox = list[tuple[str, str, str]]
Headers = dict[str, str]


def ok(response: Any, status: int = 200) -> Any:
    assert response.status_code == status, f"{response.request.url}: {response.text}"
    return response.json()["data"]


def code_from(mailbox: Mailbox, email: str) -> str:
    for to, _, body in reversed(mailbox):
        found = re.search(r"\b\d{6}\b", body)
        if to == email and found:
            return found.group()
    raise AssertionError(f"no code sent to {email}")


def sign_in(
    client: TestClient, settings: Settings, mailbox: Mailbox, email: str, name: str
) -> dict[str, Any]:
    ok(
        client.post(
            "/api/v1/auth/otp/request",
            json={"email": email, "name": name, "phone": "081234567890"},
        )
    )
    versions = current_versions(settings)
    result: dict[str, Any] = ok(
        client.post(
            "/api/v1/auth/otp/verify",
            json={
                "email": email,
                "code": code_from(mailbox, email),
                "terms_version": versions["terms"],
                "privacy_version": versions["privacy"],
            },
        )
    )
    return result


def bearer(token: str) -> Headers:
    return {"Authorization": f"Bearer {token}"}


def upload(client: TestClient, headers: Headers, kind: str, color: str = "white") -> int:
    image = io.BytesIO()
    Image.new("RGB", (40, 30), color).save(image, "PNG")
    response = client.post(
        "/api/v1/files",
        headers=headers,
        data={"kind": kind},
        files={"file": ("x.png", image.getvalue(), "image/png")},
    )
    return int(ok(response, 201)["file_id"])


def fake_provider(request: httpx2.Request) -> httpx2.Response:
    form = {key: values[0] for key, values in parse_qs(request.content.decode()).items()}
    amount = int(form.get("amount", 0))
    expires = (now_utc() + timedelta(minutes=15)).astimezone(WIB).isoformat()
    return httpx2.Response(
        200,
        json={
            "success": True,
            "data": {
                "transaction_id": "TRX-E2E-1",
                "amount": amount,
                "total_amount": amount + 37,
                "amount_uniq": 37,
                "admin_fee": 0,
                "credit_amount": amount,
                "qr_url": "https://app.buatqris.site/poto/qris/TRX-E2E-1.png",
                "expired_at": expires,
                "status": "pending",
            },
        },
    )


def test_complete_journey_ends_with_balanced_books(
    client: TestClient,
    engine: Engine,
    settings: Settings,
    mailbox: Mailbox,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(buatqris, "transport", httpx2.MockTransport(fake_provider))

    # Server bootstrap, as in docs/operasional.md.
    with write_session(engine) as session:
        cli.seed(session)
        uri = cli.create_admin(session, settings, "admin@forbis.test", "Admin", Role.SUPERADMIN)
        cli.publish_agreement(session, settings, days=30, allow_draft=True)
    totp = pyotp.TOTP(parse_qs(urlparse(uri).query)["secret"][0])

    challenge = sign_in(client, settings, mailbox, "admin@forbis.test", "Admin")
    assert challenge["totp_required"] is True
    admin = bearer(
        ok(
            client.post(
                "/api/v1/auth/totp/verify",
                json={"challenge": challenge["challenge"], "code": totp.now()},
            )
        )["token"]
    )

    seller = bearer(sign_in(client, settings, mailbox, "penjual@forbis.test", "Ahmad")["token"])
    buyer = bearer(sign_in(client, settings, mailbox, "pembeli@forbis.test", "Budi")["token"])
    categories = ok(client.get("/api/v1/categories"))
    category_id = categories[0]["id"]

    # Partner application, review, and two-sided signature.
    application = "/api/v1/me/business/application"
    steps: dict[str, dict[str, Any]] = {
        "identity": {
            "legal_name": "Ahmad",
            "nik": "3273010101900001",
            "birth_place": "Bandung",
            "birth_date": "1990-01-01",
            "address": "Jl. Pesantren No. 1, Bandung",
            "ktp_file_id": upload(client, seller, "ktp"),
            "selfie_file_id": upload(client, seller, "selfie"),
        },
        "alumni": {
            "pesantren": "Al-Ikhlas",
            "batch_year": 2008,
            "reference_name": "Ustadz Hasan",
            "reference_phone": "081298765432",
        },
        "business": {
            "name": "Kopi Santri",
            "category_id": category_id,
            "description": "Kopi sangrai",
            "city": "Bandung",
            "whatsapp": "081234567890",
            "nib": "1234567890123",
        },
        "bank": {"bank_name": "BSI", "bank_account": "7001234567", "bank_holder": "Ahmad"},
    }
    for step, body in steps.items():
        ok(client.put(f"{application}/{step}", headers=seller, json=body))
    versions = current_versions(settings)
    ok(
        client.post(
            f"{application}/submit",
            headers=seller,
            json={
                "declarations": True,
                "terms_version": versions["terms"],
                "privacy_version": versions["privacy"],
            },
        )
    )

    queue = ok(client.get("/api/v1/admin/businesses?status=menunggu_review", headers=admin))
    business_id = queue[0]["id"]
    ok(
        client.post(
            f"/api/v1/admin/businesses/{business_id}/approve",
            headers=admin,
            json={"alumni_verified": True},
        )
    )

    agreement = ok(client.get("/api/v1/me/business/agreement", headers=seller))
    ok(client.post("/api/v1/me/otp", headers=seller, json={"purpose": "agreement_sign"}))
    ok(
        client.post(
            "/api/v1/me/business/agreement/sign",
            headers=seller,
            json={
                "version_id": agreement["version_id"],
                "signed_name": "Ahmad",
                "checklist": ["infaq", "pencairan", "terlarang", "sanksi"],
                "otp_code": code_from(mailbox, "penjual@forbis.test"),
            },
        )
    )
    ok(client.post("/api/v1/me/otp", headers=admin, json={"purpose": "agreement_sign"}))
    ok(
        client.post(
            f"/api/v1/admin/businesses/{business_id}/countersign",
            headers=admin,
            json={
                "version_id": agreement["version_id"],
                "signed_name": "Admin",
                "otp_code": code_from(mailbox, "admin@forbis.test"),
            },
        )
    )
    assert ok(client.get("/api/v1/me/business", headers=seller))["status"] == "aktif"
    pdf = client.get("/api/v1/me/business/agreement/file", headers=seller)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")

    # Sell, pay, deliver.
    product = ok(
        client.post(
            "/api/v1/me/products",
            headers=seller,
            json={
                "kind": "produk",
                "name": "Kopi 250 g",
                "category_id": category_id,
                "price": 100_000,
                "status": "aktif",
            },
        ),
        201,
    )
    public = client.get("/api/v1/products?q=Kopi").json()["data"]
    assert [item["slug"] for item in public] == [product["slug"]]

    order = ok(
        client.post(
            "/api/v1/orders",
            headers=buyer,
            json={
                "client_key": "e2e-order-1",
                "items": [{"product_id": product["id"], "qty": 1}],
                "delivery_method": "kurir",
                "recipient_name": "Budi",
                "recipient_phone": "081211112222",
                "address": "Jl. Merdeka 2",
            },
        ),
        201,
    )
    order_url = f"/api/v1/orders/{order['id']}"
    detail = ok(client.get(order_url, headers=buyer))
    offered = ok(
        client.post(
            f"/api/v1/me/sales/{order['id']}/offer",
            headers=seller,
            json={
                "items": [{"id": detail["items"][0]["id"], "price": 100_000}],
                "shipping_cost": 10_000,
            },
        )
    )
    ok(
        client.post(
            f"{order_url}/accept",
            headers=buyer,
            json={"offer_version": offered["offer_version"]},
        )
    )
    payment = ok(client.post(f"{order_url}/payments", headers=buyer))
    webhook = json.dumps(
        {
            "event": "payment.success",
            "transaction_id": payment["transaction_id"],
            "status": "success",
            "amount": 110_000,
            "total_amount": 110_037,
            "credit_amount": 110_000,
            "admin_fee": 0,
            "is_test": True,
        }
    ).encode()
    secret = settings.buatqris_signing_secret.get_secret_value().encode()
    signature = "sha256=" + hmac.new(secret, webhook, hashlib.sha256).hexdigest()
    hook = client.post(
        "/webhooks/buatqris", content=webhook, headers={"X-BuatQris-Signature": signature}
    )
    assert hook.status_code == 200, hook.text
    assert ok(client.get(order_url, headers=buyer))["status"] == "dibayar"
    ok(client.post(f"/api/v1/me/sales/{order['id']}/ship", headers=seller, json={}))
    ok(client.post(f"{order_url}/complete", headers=buyer))

    # Money out: reconcile, pay the seller, disburse the infaq, reconcile again.
    def reconcile(buatqris_balance: int, bank: int) -> int:
        result = ok(
            client.post(
                "/api/v1/admin/reconciliations",
                headers=admin,
                json={"buatqris_balance": buatqris_balance, "bank_balance": bank, "in_transit": 0},
            ),
            201,
        )
        return int(result["difference"])

    assert reconcile(110_000, 0) == 0
    assert ok(client.get("/api/v1/me/balance", headers=seller))["balance"] == 105_000
    payout = ok(
        client.post(
            "/api/v1/admin/payouts",
            headers=admin,
            json={"business_id": business_id, "amount": 102_500, "bank_fee": 2_500},
        ),
        201,
    )
    ok(
        client.post(
            f"/api/v1/admin/payouts/{payout['id']}/sent",
            headers=admin,
            json={"proof_file_id": upload(client, admin, "bukti")},
        )
    )
    ok(
        client.post(
            "/api/v1/admin/disbursements",
            headers=admin,
            json={
                "recipient": "Lembaga Wakaf",
                "amount": 5_000,
                "bank_fee": 0,
                "proof_file_id": upload(client, admin, "bukti"),
                "public_proof_file_id": upload(client, admin, "bukti", "black"),
            },
        ),
        201,
    )
    assert reconcile(0, 0) == 0
    infaq = ok(client.get("/api/v1/infaq"))
    assert (infaq["collected"], infaq["disbursed"], infaq["balance"]) == (5_000, 5_000, 0)

    # Every background job runs cleanly against this state.
    for job in all_jobs():
        run_job(engine, settings, job, force=True)
    with Session(engine) as session:
        failed = session.execute(
            select(JobState.name, JobState.last_error).where(JobState.last_error.is_not(None))
        ).all()
    assert failed == []
    assert any(to == "pembeli@forbis.test" for to, _, _ in mailbox)
