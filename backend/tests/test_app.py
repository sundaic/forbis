import sqlite3
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.core.errors import AppError, validation_message
from app.main import create_app


def test_healthz_returns_envelope_and_security_headers(client: TestClient) -> None:
    response = client.get("/healthz")

    assert response.json() == {"data": {"status": "ok"}, "meta": None}
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-store"
    assert len(response.headers["x-request-id"]) == 32


@pytest.mark.parametrize(("sent", "kept"), [("abc-123", True), ("bad id\t{}", False)])
def test_request_id_is_echoed_only_when_safe(client: TestClient, sent: str, kept: bool) -> None:
    response = client.get("/healthz", headers={"X-Request-ID": sent})

    assert (response.headers["x-request-id"] == sent) is kept


def test_readyz_is_503_until_migrated(client: TestClient) -> None:
    response = client.get("/readyz")

    assert response.status_code == 503
    assert response.json()["data"]["migration_current"] is False


def test_readyz_is_200_after_migration(migrate: None, client: TestClient) -> None:
    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json()["data"] == {"db": True, "migration_current": True, "disk_ok": True}


@pytest.mark.parametrize(
    ("method", "path", "status", "code"),
    [("GET", "/api/v1/nope", 404, "NOT_FOUND"), ("POST", "/healthz", 405, "METHOD_NOT_ALLOWED")],
)
def test_framework_errors_use_envelope(
    client: TestClient, method: str, path: str, status: int, code: str
) -> None:
    response = client.request(method, path)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code


class Payload(BaseModel):
    age: int


def test_validation_error_lists_fields_without_echoing_input(
    app: FastAPI, client: TestClient
) -> None:
    @app.post("/echo")
    def echo(payload: Payload) -> None: ...

    response = client.post("/echo", json={"age": "rahasia-123"})

    assert response.status_code == 422
    assert list(response.json()["error"]["details"]) == ["age"]
    assert "rahasia-123" not in response.text


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (AppError(409, "CONFLICT", "Bentrok"), 409, "CONFLICT"),
        (RuntimeError("password=rahasia"), 500, "INTERNAL_ERROR"),
        (
            OperationalError("x", {}, sqlite3.OperationalError("database is locked")),
            503,
            "SERVICE_BUSY",
        ),
        (
            OperationalError("x", {}, sqlite3.OperationalError("disk I/O error")),
            500,
            "INTERNAL_ERROR",
        ),
    ],
)
def test_raised_errors_are_mapped_without_leaking(
    app: FastAPI, client: TestClient, error: Exception, status: int, code: str
) -> None:
    @app.get("/boom")
    def boom() -> None:
        raise error

    response = client.get("/boom")

    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert "rahasia" not in response.text
    assert response.headers["x-request-id"]


def test_operation_ids_are_stable(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert paths["/healthz"]["get"]["operationId"] == "system_healthz"


PRODUCTION: dict[str, Any] = {
    "env": "production",
    "email_backend": "smtp",
    "smtp_host": "smtp.forbis.test",
    "public_base_url": "https://forbis.test",
    "buatqris_fee_by": "user",
    "buatqris_test": False,
    **{
        name: "terisi"
        for name, field in Settings.model_fields.items()
        if str(field.default).startswith("[")
    },
}


def test_production_hides_api_docs(database_url: str) -> None:
    app = create_app(Settings(database_url=database_url, **PRODUCTION))

    with TestClient(app) as client:
        assert client.get("/openapi.json").status_code == 404
        assert client.get("/docs").status_code == 404


def test_production_refuses_unfilled_legal_text(database_url: str) -> None:
    with pytest.raises(ValidationError, match="isian legal"):
        Settings(database_url=database_url, **{**PRODUCTION, "legal_nib": "[NIB]"})


def test_missing_env_refuses_to_start(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ENV", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_media_is_served_by_the_api_only_in_local(client: TestClient, settings: Settings) -> None:
    (settings.media_dir / "products").mkdir(parents=True)
    (settings.media_dir / "products" / "a.webp").write_bytes(b"img")

    assert client.get("/media/products/a.webp").content == b"img"
    assert client.get("/media/../private/x").status_code == 404


@pytest.mark.parametrize(
    ("error", "message"),
    [
        ({"type": "missing", "msg": "Field required"}, "Wajib diisi"),
        (
            {"type": "string_too_short", "msg": "x", "ctx": {"min_length": 2}},
            "Minimal 2 karakter",
        ),
        (
            {"type": "value_error", "msg": "Value error, Nomor HP tidak valid"},
            "Nomor HP tidak valid",
        ),
        ({"type": "something_new", "msg": "English"}, "Isian tidak valid"),
    ],
)
def test_validation_messages_are_indonesian(error: dict[str, Any], message: str) -> None:
    assert validation_message(error) == message
