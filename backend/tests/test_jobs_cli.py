"""The background runner and the server command line."""

import smtplib
from datetime import timedelta
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app import cli
from app.core import crypto, files, mail
from app.core.config import Settings, get_settings
from app.core.db import write_session
from app.core.enums import FileKind, Role
from app.core.time import now_utc
from app.jobs import MAX_ATTEMPTS, Job, cleanup, run_job, send_outbox, stale_jobs
from app.models import AdminAlert, AuthSession, EmailOutbox, JobState, StoredFile, User
from tests import factories as f


def outbox(engine: Engine) -> list[EmailOutbox]:
    with Session(engine) as session:
        return list(session.scalars(select(EmailOutbox).order_by(EmailOutbox.id)))


def failing(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    def deliver(*_: object) -> None:
        raise error

    monkeypatch.setattr(mail, "deliver", deliver)


def test_temporary_mail_failure_is_retried_later(
    engine: Engine, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    failing(monkeypatch, smtplib.SMTPServerDisconnected())
    with write_session(engine) as session:
        mail.enqueue(session, "a@forbis.test", "t", "s", "isi")

    send_outbox(engine, settings)

    (row,) = outbox(engine)
    assert (row.attempts, row.sent_at) == (1, None)
    assert row.next_attempt_at > now_utc()


def test_permanent_mail_failure_stops_and_alerts(
    engine: Engine, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    failing(monkeypatch, smtplib.SMTPResponseException(550, b"no such user"))
    with write_session(engine) as session:
        mail.enqueue(session, "a@forbis.test", "t", "s", "isi")

    send_outbox(engine, settings)

    assert outbox(engine)[0].attempts == MAX_ATTEMPTS
    with Session(engine) as session:
        assert session.scalar(select(AdminAlert.key)) == "email_failed"


def test_a_locked_job_is_not_run_twice_and_failures_are_recorded(
    engine: Engine, settings: Settings
) -> None:
    runs: list[int] = []

    def nested(current: Engine, current_settings: Settings) -> None:
        runs.append(1)
        assert run_job(current, current_settings, job, force=True) is False
        raise ValueError("boom")

    job = Job("probe", 60, nested)

    assert run_job(engine, settings, job) is True
    assert run_job(engine, settings, job) is False  # not due yet

    assert runs == [1]
    with Session(engine) as session:
        state = session.get_one(JobState, "probe")
        assert (state.last_error, state.locked_until) == ("ValueError", None)
    assert "email_outbox" in stale_jobs(engine)  # never ran


def test_cleanup_removes_expired_sessions_and_unused_files(
    engine: Engine, settings: Settings
) -> None:
    user = f.make_user(engine)
    f.auth(engine, user)
    with write_session(engine) as session:
        session.scalars(select(AuthSession)).one().expires_at = now_utc() - timedelta(minutes=1)
        stored = files.save_upload(session, settings, user.id, FileKind.BUKTI, b"%PDF-1.4 x")
        stored.created_at = now_utc() - timedelta(days=2)
    path = files.disk_path(settings, stored)

    cleanup(engine, settings)

    assert not path.exists()
    with Session(engine) as session:
        assert session.scalar(select(StoredFile.id)) is None
        assert session.scalar(select(AuthSession.id)) is None


def test_init_env_adds_secrets_once(tmp_path: Path) -> None:
    path = tmp_path / ".env"

    cli.init_env(path)
    first = path.read_text()
    cli.init_env(path)

    assert path.read_text() == first
    assert "DATA_ENCRYPTION_KEYS=" in first and path.stat().st_mode & 0o777 == 0o600


def test_admin_bootstrap_and_emergency_session(engine: Engine, settings: Settings) -> None:
    with write_session(engine) as session:
        uri = cli.create_admin(session, settings, "A@Forbis.test", "A", Role.KEUANGAN)
    with write_session(engine) as session:
        again = cli.reset_totp(session, settings, "a@forbis.test")
        token = cli.admin_session(session, "a@forbis.test")

    assert uri.startswith("otpauth://") and again != uri
    with Session(engine) as session:
        assert session.scalar(select(AuthSession.token_hash)) == crypto.sha256_hex(token.encode())
    with pytest.raises(SystemExit), write_session(engine) as session:
        cli.create_admin(session, settings, "b@forbis.test", "B", Role.USER)


def test_publish_requires_legal_values_and_is_once_per_version(
    engine: Engine, settings: Settings
) -> None:
    with pytest.raises(SystemExit, match="isian legal"), write_session(engine) as session:
        cli.publish_agreement(session, settings, days=30, allow_draft=False)
    with write_session(engine) as session:
        cli.publish_agreement(session, settings, days=30, allow_draft=True)
    with pytest.raises(SystemExit, match="sudah terbit"), write_session(engine) as session:
        cli.publish_agreement(session, settings, days=30, allow_draft=True)


def test_key_rotation_keeps_data_readable_with_the_new_key_only(
    engine: Engine, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    with write_session(engine) as session:
        cli.create_admin(session, settings, "a@forbis.test", "A", Role.SUPERADMIN)
        user = session.scalars(select(User)).one()
        stored = files.save_upload(session, settings, user.id, FileKind.BUKTI, b"%PDF-1.4 rahasia")
    old = settings.data_encryption_keys.get_secret_value()
    new = Fernet.generate_key().decode()
    monkeypatch.setenv("DATA_ENCRYPTION_KEYS", f"{new},{old}")
    get_settings.cache_clear()

    with write_session(engine) as session:
        assert cli.rotate_keys(session, get_settings()) == 2

    monkeypatch.setenv("DATA_ENCRYPTION_KEYS", new)
    get_settings.cache_clear()
    assert files.read_bytes(get_settings(), stored) == b"%PDF-1.4 rahasia"
    with Session(engine) as session:
        secret = session.scalars(select(User.totp_secret)).one()
    assert secret and crypto.decrypt_text(get_settings(), secret)
