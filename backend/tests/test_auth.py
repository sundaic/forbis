import re
import smtplib
import time
from datetime import timedelta
from typing import Any

import pyotp
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, func, select, update

from app.auth.service import consume_otp
from app.core import crypto, mail
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import BusinessStatus, OtpPurpose, Role
from app.core.errors import AppError
from app.core.time import now_utc
from app.models import (
    AdminAlert,
    Business,
    EmailOtp,
    EmailOutbox,
    RateLimit,
    User,
    UserConsent,
)
from tests.factories import auth, make_business, make_order, make_product, make_user

Mailbox = list[tuple[str, str, str]]
VERSIONS = {"terms_version": "1.0", "privacy_version": "1.0"}
EMAIL = "siti@example.com"


def reset_limits(engine: Engine) -> None:
    with write_session(engine) as session:
        session.execute(delete(RateLimit))


def last_code(mailbox: Mailbox, to: str) -> str:
    body = next(body for address, _, body in reversed(mailbox) if address == to)
    found = re.search(r"\b\d{6}\b", body)
    assert found
    return found.group()


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


def request_code(
    client: TestClient, engine: Engine, mailbox: Mailbox, email: str = EMAIL, **body: Any
) -> str:
    reset_limits(engine)
    response = client.post("/api/v1/auth/otp/request", json={"email": email, **body})
    assert response.status_code == 200, response.text
    return last_code(mailbox, email)


def verify(client: TestClient, code: str, email: str = EMAIL, **headers: str) -> Any:
    return client.post(
        "/api/v1/auth/otp/verify",
        json={"email": email, "code": code, "device_name": "HP", **VERSIONS},
        headers=headers,
    )


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def error(response: Any) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def count(engine: Engine, model: Any) -> int:
    with write_session(engine) as session:
        return session.scalar(select(func.count()).select_from(model)) or 0


def admin_user(engine: Engine, settings: Settings) -> tuple[User, pyotp.TOTP]:
    secret = pyotp.random_base32()
    user = make_user(engine, Role.SUPERADMIN, totp_secret=crypto.encrypt_text(settings, secret))
    return user, pyotp.TOTP(secret)


# --- sign in ----------------------------------------------------------------------------


def test_register_then_use_and_logout(client: TestClient, engine: Engine, mailbox: Mailbox) -> None:
    code = request_code(client, engine, mailbox, name="Siti", phone="0812-3456-7890")
    assert count(engine, User) == 0  # A3: no account before a correct code

    response = verify(client, code)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["expires_at"].endswith("+07:00")
    assert data["user"]["phone"] == "+6281234567890"
    assert data["user"]["role"] == "user"
    assert data["user"]["business"] is None
    assert data["user"]["pending_consents"] == []
    assert count(engine, UserConsent) == 2
    headers = bearer(data["token"])
    assert client.get("/api/v1/me", headers=headers).json()["data"]["email"] == EMAIL
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    assert error(client.get("/api/v1/me", headers=headers)) == (401, "UNAUTHENTICATED")


def test_a1_existing_email_signs_in_without_overwriting(
    client: TestClient, engine: Engine, mailbox: Mailbox
) -> None:
    user = make_user(engine, email=EMAIL, name="Lama")
    reset_limits(engine)
    known = client.post("/api/v1/auth/otp/request", json={"email": EMAIL, "name": "Baru"})
    unknown = client.post("/api/v1/auth/otp/request", json={"email": "x@example.com"})
    assert known.json() == unknown.json()
    assert known.json()["data"] == {"expires_in": 600, "retry_after": 60}

    response = verify(client, last_code(mailbox, EMAIL))

    assert response.json()["data"]["user"]["id"] == user.id
    assert response.json()["data"]["user"]["name"] == "Lama"


def test_unknown_email_without_name_keeps_code(
    client: TestClient, engine: Engine, mailbox: Mailbox
) -> None:
    code = request_code(client, engine, mailbox)

    for _ in range(2):
        response = verify(client, code)
        assert error(response) == (422, "VALIDATION_ERROR")
        assert "name" in response.json()["error"]["details"]

    with write_session(engine) as session:
        assert session.scalars(select(EmailOtp.used_at)).all() == [None]


def test_stale_document_version_is_rejected(
    client: TestClient, engine: Engine, mailbox: Mailbox
) -> None:
    code = request_code(client, engine, mailbox, name="Siti")
    body = {"email": EMAIL, "code": code, **VERSIONS, "terms_version": "0.9"}

    response = client.post("/api/v1/auth/otp/verify", json=body)

    assert error(response) == (422, "VALIDATION_ERROR")
    assert verify(client, code).status_code == 200


def test_a2_used_and_expired_codes(client: TestClient, engine: Engine, mailbox: Mailbox) -> None:
    code = request_code(client, engine, mailbox, name="Siti")
    assert verify(client, code).status_code == 200
    assert error(verify(client, code)) == (401, "OTP_INVALID")

    code = request_code(client, engine, mailbox)
    with write_session(engine) as session:
        session.execute(update(EmailOtp).values(expires_at=now_utc() - timedelta(seconds=1)))
    assert error(verify(client, code)) == (401, "OTP_EXPIRED")


def test_a2_newest_three_codes_and_ten_failures_burn_all(
    client: TestClient, engine: Engine, mailbox: Mailbox
) -> None:
    codes = [request_code(client, engine, mailbox, name="Siti") for _ in range(4)]
    bad = next(f"{n:06d}" for n in range(10) if f"{n:06d}" not in codes)
    # the 4th-newest code no longer counts as valid, and trying it is a failure
    assert error(verify(client, codes[0])) == (401, "OTP_INVALID")
    for _ in range(8):
        assert error(verify(client, bad)) == (401, "OTP_INVALID")

    assert error(verify(client, bad)) == (429, "RATE_LIMITED")

    for code in codes:
        assert error(verify(client, code)) == (401, "OTP_INVALID")


def test_older_of_three_codes_still_works(
    client: TestClient, engine: Engine, mailbox: Mailbox
) -> None:
    codes = [request_code(client, engine, mailbox, name="Siti") for _ in range(3)]

    assert verify(client, codes[0]).status_code == 200


def test_a5_request_limits(client: TestClient, engine: Engine, mailbox: Mailbox) -> None:
    def send(ip: str) -> Any:
        return client.post(
            "/api/v1/auth/otp/request", json={"email": EMAIL}, headers={"X-Client-IP": ip}
        )

    def clear_cooldown() -> None:
        with write_session(engine) as session:
            session.execute(delete(RateLimit).where(RateLimit.key.like("otp:wait:%")))

    assert send("10.0.0.1").status_code == 200
    again = send("10.0.0.1")
    assert error(again) == (429, "RATE_LIMITED")
    assert int(again.headers["Retry-After"]) <= 60
    statuses = []
    for _ in range(4):
        clear_cooldown()
        statuses.append(send("10.0.0.1").status_code)
    assert statuses == [200, 200, 200, 429]  # 5 per hour per email and IP
    clear_cooldown()
    assert send("10.0.0.2").status_code == 200  # the owner is not locked out


def test_delivery_failure_is_reported_and_alerted(
    client: TestClient, engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: Any) -> None:
        raise smtplib.SMTPServerDisconnected("down")

    monkeypatch.setattr(mail, "deliver", fail)

    response = client.post("/api/v1/auth/otp/request", json={"email": EMAIL})

    assert error(response) == (502, "PROVIDER_ERROR")
    assert count(engine, AdminAlert) == 1


def test_disabled_account_is_refused(client: TestClient, engine: Engine, mailbox: Mailbox) -> None:
    make_user(engine, email=EMAIL, disabled_at=now_utc())
    code = request_code(client, engine, mailbox)

    assert error(verify(client, code)) == (403, "ACCOUNT_DISABLED")


# --- admin ------------------------------------------------------------------------------


def challenge_for(client: TestClient, engine: Engine, mailbox: Mailbox, user: User) -> str:
    code = request_code(client, engine, mailbox, email=user.email)
    response = verify(client, code, email=user.email)
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["totp_required"] is True
    assert "token" not in data
    return str(data["challenge"])


def totp(client: TestClient, challenge: str, code: str) -> Any:
    return client.post("/api/v1/auth/totp/verify", json={"challenge": challenge, "code": code})


def test_admin_needs_totp(
    client: TestClient, engine: Engine, settings: Settings, mailbox: Mailbox
) -> None:
    user, generator = admin_user(engine, settings)
    challenge = challenge_for(client, engine, mailbox, user)
    assert error(client.get("/api/v1/me", headers=bearer(challenge))) == (
        401,
        "UNAUTHENTICATED",
    )
    code = generator.at(int(time.time()) - 30)  # one step of clock drift

    response = totp(client, challenge, code)

    assert response.status_code == 200, response.text
    headers = bearer(response.json()["data"]["token"])
    assert client.get("/api/v1/me", headers=headers).json()["data"]["role"] == "superadmin"
    # the challenge is single use and the time step cannot be replayed
    assert error(totp(client, challenge, generator.now())) == (401, "UNAUTHENTICATED")
    second = challenge_for(client, engine, mailbox, user)
    assert error(totp(client, second, code)) == (401, "TOTP_INVALID")


def test_admin_totp_failures_are_limited(
    client: TestClient, engine: Engine, settings: Settings, mailbox: Mailbox
) -> None:
    user, generator = admin_user(engine, settings)
    challenge = challenge_for(client, engine, mailbox, user)
    stale = generator.at(int(time.time()) - 300)

    for _ in range(5):
        assert error(totp(client, challenge, stale)) == (401, "TOTP_INVALID")

    assert error(totp(client, challenge, generator.now())) == (429, "RATE_LIMITED")


def test_admin_cannot_sign_in_from_android(
    client: TestClient, engine: Engine, settings: Settings, mailbox: Mailbox
) -> None:
    user, _ = admin_user(engine, settings)
    code = request_code(client, engine, mailbox, email=user.email)

    response = verify(client, code, email=user.email, **{"X-Client": "android"})

    assert error(response) == (403, "FORBIDDEN")


# --- profile and devices ----------------------------------------------------------------


def test_profile_update(client: TestClient, engine: Engine) -> None:
    user = make_user(engine)
    business = make_business(engine, user)
    headers = auth(engine, user)

    response = client.patch(
        "/api/v1/me",
        json={"name": "Nama Baru", "city": "Garut", "phone": None},
        headers=headers,
    )

    data = response.json()["data"]
    assert (data["name"], data["city"], data["phone"]) == ("Nama Baru", "Garut", None)
    assert data["business"] == {"id": business.id, "status": "aktif"}
    for body in ({"role": "superadmin"}, {"email": "a@example.com"}, {"name": None}):
        assert error(client.patch("/api/v1/me", json=body, headers=headers)) == (
            422,
            "VALIDATION_ERROR",
        )


def test_s11_list_and_revoke_devices(client: TestClient, engine: Engine) -> None:
    user = make_user(engine)
    mine, lost = auth(engine, user), auth(engine, user)
    stranger = auth(engine, make_user(engine))

    page = client.get("/api/v1/me/sessions", headers=mine).json()

    assert page["meta"]["total"] == 2
    other_id = next(item["id"] for item in page["data"] if not item["current"])
    url = f"/api/v1/me/sessions/{other_id}"
    assert error(client.delete(url, headers=stranger)) == (404, "NOT_FOUND")
    assert client.delete(url, headers=mine).status_code == 200
    assert client.get("/api/v1/me", headers=lost).status_code == 401

    again = auth(engine, user)
    assert client.post("/api/v1/auth/logout-all", headers=mine).status_code == 200
    assert client.get("/api/v1/me", headers=again).status_code == 401
    assert client.get("/api/v1/me", headers=stranger).status_code == 200


@pytest.mark.parametrize("path", ["/api/v1/me", "/api/v1/me/sessions"])
def test_session_is_required(client: TestClient, engine: Engine, path: str) -> None:
    assert error(client.get(path)) == (401, "UNAUTHENTICATED")


def test_action_code_is_bound_to_user_and_purpose(
    client: TestClient, engine: Engine, settings: Settings, mailbox: Mailbox
) -> None:
    user = make_user(engine, Role.KEUANGAN)
    response = client.post(
        "/api/v1/me/otp", json={"purpose": "bank_change"}, headers=auth(engine, user)
    )
    assert response.status_code == 200, response.text
    code = last_code(mailbox, user.email)

    def consume(user_id: int, purpose: OtpPurpose) -> int:
        return consume_otp(
            engine,
            settings,
            user_id=user_id,
            email=user.email,
            purpose=purpose,
            code=code,
        )

    for user_id, purpose in (
        (user.id + 1, OtpPurpose.BANK_CHANGE),
        (user.id, OtpPurpose.AGREEMENT_SIGN),
    ):
        with pytest.raises(AppError) as caught:
            consume(user_id, purpose)
        assert caught.value.code == "OTP_INVALID"
    assert consume(user.id, OtpPurpose.BANK_CHANGE) > 0
    with pytest.raises(AppError):
        consume(user.id, OtpPurpose.BANK_CHANGE)
    assert error(
        client.post("/api/v1/me/otp", json={"purpose": "login"}, headers=auth(engine, user))
    ) == (422, "VALIDATION_ERROR")


def test_email_change(client: TestClient, engine: Engine, mailbox: Mailbox) -> None:
    user = make_user(engine)
    make_business(engine, user)
    make_user(engine, email="taken@example.com")
    headers = auth(engine, user)
    url = "/api/v1/me/email/request"
    taken = client.post(url, json={"new_email": "taken@example.com"}, headers=headers)
    assert error(taken) == (409, "CONFLICT")
    sent = client.post(url, json={"new_email": "Baru@Example.com"}, headers=headers)
    assert sent.status_code == 200, sent.text
    old_code = last_code(mailbox, user.email)
    new_code = last_code(mailbox, "baru@example.com")

    def confirm(old: str, new: str) -> Any:
        return client.post(
            "/api/v1/me/email/confirm",
            json={"old_code": old, "new_code": new},
            headers=headers,
        )

    assert error(confirm(old_code, wrong(new_code))) == (401, "OTP_INVALID")
    assert error(confirm(wrong(old_code), new_code)) == (401, "OTP_INVALID")
    response = confirm(old_code, new_code)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["user"]["email"] == "baru@example.com"
    assert client.get("/api/v1/me", headers=headers).status_code == 401
    with write_session(engine) as session:
        business = session.scalars(select(Business)).one()
        assert business.payout_hold_until is not None
        assert business.payout_hold_until > now_utc() + timedelta(hours=71)
        assert session.scalars(select(EmailOutbox.to)).all() == [user.email]


def test_a6_delete_account_blocked_then_anonymized(client: TestClient, engine: Engine) -> None:
    buyer = make_user(engine)
    business = make_business(engine, make_user(engine), BusinessStatus.AKTIF)
    order = make_order(engine, buyer, business, make_product(engine, business))
    headers = auth(engine, buyer)

    blocked = client.delete("/api/v1/me", headers=headers)

    assert error(blocked) == (409, "ACCOUNT_HAS_OBLIGATIONS")
    assert blocked.json()["error"]["details"]["obligations"] == ["pesanan Anda belum selesai"]
    with write_session(engine) as session:
        session.get_one(type(order), order.id).status = "batal"
    assert client.delete("/api/v1/me", headers=headers).status_code == 200
    assert client.get("/api/v1/me", headers=headers).status_code == 401
    with write_session(engine) as session:
        assert session.get_one(User, buyer.id).email == f"deleted+{buyer.id}@invalid"


def test_last_superadmin_cannot_delete_itself(client: TestClient, engine: Engine) -> None:
    user = make_user(engine, Role.SUPERADMIN)

    response = client.delete("/api/v1/me", headers=auth(engine, user))

    assert error(response) == (409, "LAST_SUPERADMIN")


def test_consents_and_legal_texts(client: TestClient, engine: Engine) -> None:
    headers = auth(engine, make_user(engine))
    pending = client.get("/api/v1/me", headers=headers).json()["data"]["pending_consents"]
    assert [item["document"] for item in pending] == ["terms", "privacy"]

    for _ in range(2):  # repeating is harmless
        response = client.post(
            "/api/v1/me/consents",
            json={"document": "terms", "version": "1.0"},
            headers=headers,
        )
        assert response.status_code == 200, response.text

    assert [c["document"] for c in response.json()["data"]["pending_consents"]] == ["privacy"]
    assert count(engine, UserConsent) == 1
    stale = client.post(
        "/api/v1/me/consents", json={"document": "privacy", "version": "0.1"}, headers=headers
    )
    assert error(stale) == (422, "VALIDATION_ERROR")
    for name in ("terms", "privacy"):
        document = client.get(f"/api/v1/legal/{name}").json()["data"]
        assert document["version"] == "1.0"
        assert document["content"]
    assert client.get("/api/v1/legal/agreement").status_code == 422
