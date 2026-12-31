"""Server-side administration: `python -m app.cli <command>`."""

import argparse
import json
import secrets
import sys
from datetime import timedelta
from pathlib import Path

import pyotp
from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import demo
from app.core import crypto, legal
from app.core.audit import audit
from app.core.auth import revoke_sessions
from app.core.config import ROOT_DIR, Settings, get_settings
from app.core.db import make_engine, write_session
from app.core.enums import ADMIN_ROLES, Role, SessionKind
from app.core.rules import has_marketplace_activity
from app.core.time import now_utc
from app.models import AgreementVersion, AuthSession, Category, SellerIdentity, StoredFile, User

CATEGORIES = ("Makanan", "Fashion", "Jasa", "Pendidikan", "Lainnya")


def init_env(path: Path) -> None:
    """Appends missing required values with fresh local secrets. Never overwrites."""
    text = path.read_text() if path.exists() else "ENV=local\n"
    present = {line.split("=", 1)[0] for line in text.splitlines() if "=" in line}
    values = {
        "DATA_ENCRYPTION_KEYS": Fernet.generate_key().decode(),
        "NIK_HMAC_KEY": secrets.token_hex(32),
        "OTP_HMAC_KEY": secrets.token_hex(32),
        "ADMIN_ALERT_EMAIL": "admin@localhost",
    }
    added = [f"{key}={value}" for key, value in values.items() if key not in present]
    if added:
        path.write_text(text.rstrip("\n") + "\n" + "\n".join(added) + "\n")
    path.chmod(0o600)


def seed(session: Session) -> None:
    existing = set(session.scalars(select(Category.name)))
    for name in CATEGORIES:
        if name not in existing:
            session.add(Category(name=name, slug=name.lower()))


def _new_totp(settings: Settings, user: User) -> str:
    secret = pyotp.random_base32()
    user.totp_secret = crypto.encrypt_text(settings, secret)
    user.totp_last_step = None
    return pyotp.TOTP(secret).provisioning_uri(user.email, issuer_name="Forbis")


def create_admin(session: Session, settings: Settings, email: str, name: str, role: Role) -> str:
    """Creates or promotes an admin and returns the TOTP enrolment URI."""
    if role not in ADMIN_ROLES:
        raise SystemExit("role harus verifikator, keuangan, atau superadmin")
    email = email.strip().lower()
    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(name=name, email=email, email_verified_at=now_utc())
        session.add(user)
    elif user.role == Role.USER and has_marketplace_activity(session, user.id):
        raise SystemExit("akun ini pembeli atau penjual; pakai email lain untuk admin")
    user.role, user.disabled_at = role, None
    session.flush()
    revoke_sessions(session, user.id)
    uri = _new_totp(settings, user)
    audit(session, None, "admin.created", f"user:{user.id}", {"role": role})
    return uri


def _admin(session: Session, email: str) -> User:
    user = session.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None or user.role not in ADMIN_ROLES:
        raise SystemExit("admin tidak ditemukan")
    return user


def reset_totp(session: Session, settings: Settings, email: str) -> str:
    user = _admin(session, email)
    revoke_sessions(session, user.id)
    uri = _new_totp(settings, user)
    audit(session, None, "admin.totp_reset", f"user:{user.id}")
    return uri


def admin_session(session: Session, email: str) -> str:
    """Break-glass access for when email delivery is down."""
    user = _admin(session, email)
    token = secrets.token_urlsafe(32)
    now = now_utc()
    session.add(
        AuthSession(
            token_hash=crypto.sha256_hex(token.encode()),
            user_id=user.id,
            kind=SessionKind.ADMIN,
            expires_at=now + timedelta(minutes=15),
            absolute_expires_at=now + timedelta(minutes=15),
            last_seen_at=now,
            ip="cli",
        )
    )
    audit(session, None, "admin.emergency_session", f"user:{user.id}")
    return token


def publish_agreement(session: Session, settings: Settings, days: int, allow_draft: bool) -> str:
    document = legal.load(settings, "agreement", AGREEMENT_NUMBER="{{AGREEMENT_NUMBER}}")
    if not allow_draft and "[" in "".join(
        str(value)
        for value in (
            settings.legal_entity_name,
            settings.legal_nib,
            settings.legal_signer_name,
            settings.infaq_recipient,
            settings.contact_email,
            settings.court_region,
        )
    ):
        raise SystemExit("isian legal di env masih kosong (pakai --allow-draft hanya di lokal)")
    if allow_draft and settings.env == "production":
        raise SystemExit("--allow-draft tidak boleh di produksi")
    if session.scalar(
        select(AgreementVersion.id).where(AgreementVersion.version == document.version)
    ):
        raise SystemExit(f"versi {document.version} sudah terbit")
    has_previous = session.scalar(select(AgreementVersion.id).limit(1)) is not None
    session.add(
        AgreementVersion(
            version=document.version,
            content=document.content,
            sha256=crypto.sha256_hex(document.content.encode()),
            published_at=now_utc(),
            deadline_at=now_utc() + timedelta(days=days) if has_previous else None,
        )
    )
    audit(session, None, "agreement.published", f"version:{document.version}")
    return document.version


def rotate_keys(session: Session, settings: Settings) -> int:
    """Re-encrypts everything with the first key in DATA_ENCRYPTION_KEYS. Back up first."""
    count = 0
    for user in session.scalars(select(User).where(User.totp_secret.is_not(None))):
        assert user.totp_secret  # noqa: S101 - filtered above
        user.totp_secret = crypto.rotate(settings, user.totp_secret.encode()).decode()
        count += 1
    for identity in session.scalars(
        select(SellerIdentity).where(SellerIdentity.nik_encrypted.is_not(None))
    ):
        assert identity.nik_encrypted  # noqa: S101 - filtered above
        identity.nik_encrypted = crypto.rotate(settings, identity.nik_encrypted.encode()).decode()
        count += 1
    for stored in session.scalars(select(StoredFile).where(StoredFile.encrypted)):
        path = settings.private_dir / stored.path
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(crypto.rotate(settings, path.read_bytes()))
        temporary.replace(path)
        count += 1
    return count


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    env = commands.add_parser("init-env")
    env.add_argument("--path", type=Path, default=ROOT_DIR / ".env")
    commands.add_parser("seed")
    create = commands.add_parser("create-admin")
    create.add_argument("--email", required=True)
    create.add_argument("--name", required=True)
    create.add_argument("--role", type=Role, default=Role.SUPERADMIN)
    for name in ("reset-totp", "admin-session"):
        commands.add_parser(name).add_argument("--email", required=True)
    publish = commands.add_parser("publish-agreement")
    publish.add_argument("--days", type=int, default=30)
    publish.add_argument("--allow-draft", action="store_true")
    for name in ("rotate-keys", "healthcheck-jobs", "dump-openapi", "seed-demo"):
        commands.add_parser(name)
    args = parser.parse_args(argv)

    if args.command == "init-env":
        init_env(args.path)
        return
    settings = get_settings()
    if args.command == "dump-openapi":
        from app.main import create_app

        print(json.dumps(create_app(settings).openapi(), indent=2, sort_keys=True))
        return
    engine = make_engine(settings.database_url)
    if args.command == "healthcheck-jobs":
        from app.jobs import stale_jobs

        stale = stale_jobs(engine)
        if stale:
            print("job tertinggal: " + ", ".join(stale))
            sys.exit(1)
        return
    with write_session(engine) as session:
        match args.command:
            case "seed":
                seed(session)
            case "seed-demo":
                seed(session)
                session.flush()
                print(f"{demo.seed_demo(session, settings)} produk demo ditambahkan")
            case "create-admin":
                print(create_admin(session, settings, args.email, args.name, args.role))
            case "reset-totp":
                print(reset_totp(session, settings, args.email))
            case "admin-session":
                print(admin_session(session, args.email))
            case "publish-agreement":
                print(publish_agreement(session, settings, args.days, args.allow_draft))
            case "rotate-keys":
                print(f"{rotate_keys(session, settings)} data dienkripsi ulang")


if __name__ == "__main__":
    main()
