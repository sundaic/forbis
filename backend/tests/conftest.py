import os
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from cryptography.fernet import Fernet
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app.core import mail
from app.core.config import BACKEND_DIR, Settings, get_settings
from app.main import create_app

os.environ["TZ"] = "UTC"
time.tzset()


@pytest.fixture
def database_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    url = f"sqlite:///{tmp_path / 'test.db'}"
    for key, value in {
        "ENV": "local",
        "DATABASE_URL": url,
        "MEDIA_DIR": str(tmp_path / "media"),
        "PRIVATE_DIR": str(tmp_path / "private"),
        "DATA_ENCRYPTION_KEYS": Fernet.generate_key().decode(),
        "NIK_HMAC_KEY": "nik-test-key",
        "OTP_HMAC_KEY": "otp-test-key",
        "ADMIN_ALERT_EMAIL": "admin@forbis.test",
        "EMAIL_BACKEND": "console",
        "BUATQRIS_ACCOUNT_ID": "acc-test",
        "BUATQRIS_SECRET_TOKEN": "sk_test_dummy_token_000000",
        "BUATQRIS_SIGNING_SECRET": "signing-test-secret",
        "BUATQRIS_FEE_BY": "buyer",
        "BUATQRIS_TEST": "true",
    }.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()
    yield url
    get_settings.cache_clear()


@pytest.fixture
def settings(database_url: str) -> Settings:
    return get_settings()


@pytest.fixture
def migrate(database_url: str) -> None:
    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")


@pytest.fixture
def app(database_url: str) -> Iterator[FastAPI]:
    application = create_app()
    yield application
    application.state.engine.dispose()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def engine(migrate: None, app: FastAPI) -> Engine:
    """The app's own engine on a fully migrated database."""
    engine: Engine = app.state.engine
    return engine


@pytest.fixture
def mailbox(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    """Captures (to, subject, body) of mail delivered immediately or by the outbox job."""
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        mail, "deliver", lambda _settings, to, subject, body: sent.append((to, subject, body))
    )
    return sent
