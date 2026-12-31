import hmac
import logging
import secrets
import time
from datetime import timedelta

import pyotp
from fastapi import Request
from sqlalchemy import Engine, delete, func, select, update
from sqlalchemy.orm import Session

from app.auth import schemas
from app.core import crypto, legal, mail, ratelimit, rules
from app.core.audit import alert
from app.core.auth import Principal, client_of, create_session, revoke_sessions
from app.core.config import Settings
from app.core.constants import OTP_TTL_MINUTES
from app.core.db import write_session
from app.core.enums import (
    ADMIN_ROLES,
    Client,
    ConsentDoc,
    OtpPurpose,
    Role,
    SessionKind,
)
from app.core.errors import AppError, conflict, forbidden, invalid
from app.core.time import now_utc
from app.models import AuthSession, Business, EmailOtp, RateLimit, User, UserConsent

log = logging.getLogger("forbis")

RESEND_SECONDS = 60
OTP_LIVE_CODES = 3
OTP_MAX_FAILURES = 10
TOTP_MAX_FAILURES = 5
TOTP_WINDOW_SECONDS = 15 * 60
TOTP_STEP_SECONDS = 30
HOUR = 3600

SUBJECTS = {
    OtpPurpose.LOGIN: "Kode masuk Forbis",
    OtpPurpose.EMAIL_CHANGE_OLD: "Kode ganti email Forbis",
    OtpPurpose.EMAIL_CHANGE_NEW: "Kode verifikasi email baru Forbis",
    OtpPurpose.AGREEMENT_SIGN: "Kode tanda tangan perjanjian Forbis",
    OtpPurpose.BANK_CHANGE: "Kode ganti rekening Forbis",
}


# --- one-time codes ---------------------------------------------------------------------


def _code_hmac(settings: Settings, purpose: str, email: str, code: str) -> str:
    key = settings.otp_hmac_key.get_secret_value()
    return crypto.hmac_hex(key, f"{purpose}:{email}:{code}")


def _limit_request(engine: Engine, email: str, purpose: OtpPurpose, ip: str) -> None:
    # Order matters: a blocked sender must not use up the owner's cooldown or hourly quota.
    ratelimit.hit(engine, f"otp:ip:{ip}", 100, HOUR)
    ratelimit.hit(engine, f"otp:pair:{ip}:{email}", 5, HOUR)
    ratelimit.hit(engine, f"otp:wait:{purpose}:{email}", 1, RESEND_SECONDS)
    ratelimit.hit(engine, f"otp:email:{email}", 20, HOUR)


def send_codes(
    engine: Engine,
    settings: Settings,
    ip: str,
    targets: list[tuple[str, OtpPurpose]],
    *,
    user_id: int | None = None,
    name: str | None = None,
    phone: str | None = None,
) -> schemas.OtpSentOut:
    """Stores one code per (email, purpose) and mails it after the commit."""
    for email, purpose in targets:
        _limit_request(engine, email, purpose, ip)
    codes = [f"{secrets.randbelow(1_000_000):06d}" for _ in targets]
    expires_at = now_utc() + timedelta(minutes=OTP_TTL_MINUTES)
    with write_session(engine) as session:
        session.add_all(
            EmailOtp(
                email=email,
                user_id=user_id,
                purpose=purpose,
                code_hmac=_code_hmac(settings, purpose, email, code),
                payload_name=name,
                payload_phone=phone,
                expires_at=expires_at,
            )
            for (email, purpose), code in zip(targets, codes, strict=True)
        )
    for (email, purpose), code in zip(targets, codes, strict=True):
        text = (
            f"Kode Anda: {code}\n\nBerlaku {OTP_TTL_MINUTES} menit dan hanya sekali pakai. "
            "Jangan berikan kepada siapa pun. Abaikan email ini bila Anda tidak memintanya."
        )
        try:
            mail.send_now(settings, email, SUBJECTS[purpose], text)
        except OSError as error:  # includes every smtplib error
            log.error("OTP email delivery failed: %s", type(error).__name__)
            with write_session(engine) as session:
                alert(session, settings, "email_delivery", "Pengiriman email kode OTP gagal")
            raise AppError(502, "PROVIDER_ERROR", "Email gagal dikirim, coba lagi nanti") from error
    return schemas.OtpSentOut(expires_in=OTP_TTL_MINUTES * 60, retry_after=RESEND_SECONDS)


def _check_code(
    session: Session,
    settings: Settings,
    purpose: OtpPurpose,
    code: str,
    *,
    email: str | None = None,
    user_id: int | None = None,
) -> EmailOtp | AppError:
    """Finds the live code without burning it.

    A wrong guess is counted on `session`, so the error is returned rather than raised: the
    caller must let the transaction commit before raising it.
    """
    now = now_utc()
    statement = select(EmailOtp).where(EmailOtp.purpose == purpose, EmailOtp.used_at.is_(None))
    if email is not None:
        statement = statement.where(EmailOtp.email == email)
    if user_id is not None:
        statement = statement.where(EmailOtp.user_id == user_id)
    rows = session.scalars(
        statement.where(EmailOtp.expires_at > now - timedelta(days=1)).order_by(EmailOtp.id.desc())
    ).all()
    unexpired = [row for row in rows if row.expires_at > now]
    live = unexpired[:OTP_LIVE_CODES]
    for row in rows:
        if hmac.compare_digest(row.code_hmac, _code_hmac(settings, purpose, row.email, code)):
            if row in live:
                return row
            if row.expires_at <= now:
                return AppError(401, "OTP_EXPIRED", "Kode sudah kedaluwarsa, minta kode baru")
    if not live:
        if rows and not unexpired:
            return AppError(401, "OTP_EXPIRED", "Kode sudah kedaluwarsa, minta kode baru")
        return AppError(401, "OTP_INVALID", "Kode salah atau tidak berlaku")
    live[0].attempts += 1
    if sum(row.attempts for row in unexpired) < OTP_MAX_FAILURES:
        return AppError(401, "OTP_INVALID", "Kode salah atau tidak berlaku")
    for row in unexpired:
        row.used_at = now
    return AppError(
        429,
        "RATE_LIMITED",
        "Terlalu banyak kode salah, minta kode baru",
        {"retry_after_seconds": RESEND_SECONDS},
        {"Retry-After": str(RESEND_SECONDS)},
    )


def _burn(session: Session, row: EmailOtp) -> None:
    """A successful code retires every other code for the same address and purpose."""
    session.execute(
        update(EmailOtp)
        .where(
            EmailOtp.email == row.email,
            EmailOtp.purpose == row.purpose,
            EmailOtp.used_at.is_(None),
        )
        .values(used_at=now_utc())
    )


def consume_otp(
    engine: Engine,
    settings: Settings,
    *,
    user_id: int,
    email: str,
    purpose: OtpPurpose,
    code: str,
) -> int:
    """Verifies and burns a one-time code bound to this user; returns the OTP row id.

    Raises AppError 401 (OTP_INVALID / OTP_EXPIRED) and 429. Runs its own transactions so failed
    attempts are counted: call it BEFORE opening a write session.
    """
    with write_session(engine) as session:
        result = _check_code(session, settings, purpose, code, email=email, user_id=user_id)
        if isinstance(result, EmailOtp):
            _burn(session, result)
    if isinstance(result, AppError):
        raise result
    return result.id


# --- profile ----------------------------------------------------------------------------


def me(session: Session, settings: Settings, user: User) -> schemas.MeOut:
    business = session.scalar(select(Business).where(Business.owner_id == user.id))
    accepted = {
        (document, version)
        for document, version in session.execute(
            select(UserConsent.document, UserConsent.version).where(UserConsent.user_id == user.id)
        )
    }
    return schemas.MeOut(
        id=user.id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        role=user.role,
        address=user.address,
        city=user.city,
        postal_code=user.postal_code,
        business=schemas.BusinessRefOut.model_validate(business) if business else None,
        pending_consents=[
            schemas.PendingConsentOut(document=ConsentDoc(document), version=version)
            for document, version in legal.current_versions(settings).items()
            if (document, version) not in accepted
        ],
    )


def record_consent(session: Session, user_id: int, document: str, version: str, ip: str) -> None:
    exists = session.scalar(
        select(UserConsent.id).where(
            UserConsent.user_id == user_id,
            UserConsent.document == document,
            UserConsent.version == version,
        )
    )
    if exists is None:
        session.add(UserConsent(user_id=user_id, document=document, version=version, ip=ip))


def delete_account(session: Session, user: User) -> None:
    if user.role == Role.SUPERADMIN:
        others = session.scalar(
            select(func.count())
            .select_from(User)
            .where(User.role == Role.SUPERADMIN, User.disabled_at.is_(None), User.id != user.id)
        )
        if not others:
            raise conflict("Superadmin terakhir tidak bisa dihapus", "LAST_SUPERADMIN")
    obligations = rules.account_obligations(session, user.id)
    if obligations:
        raise AppError(
            409,
            "ACCOUNT_HAS_OBLIGATIONS",
            "Akun belum bisa dihapus: " + ", ".join(obligations),
            {"obligations": obligations},
        )
    rules.anonymize(session, user)


# --- signing in -------------------------------------------------------------------------


def _require_current_versions(settings: Settings, body: schemas.OtpVerifyIn) -> dict[str, str]:
    current = legal.current_versions(settings)
    sent = {"terms": body.terms_version, "privacy": body.privacy_version}
    for document, version in current.items():
        if sent[document] != version:
            raise invalid(f"{document}_version", "Versi dokumen sudah berubah, muat ulang halaman")
    return current


def sign_in(
    engine: Engine,
    settings: Settings,
    body: schemas.OtpVerifyIn,
    request: Request,
    ip: str,
) -> schemas.SessionOut | schemas.ChallengeOut:
    versions = _require_current_versions(settings, body)
    with write_session(engine) as session:
        row = _check_code(session, settings, OtpPurpose.LOGIN, body.code, email=body.email)
        if isinstance(row, EmailOtp):
            return _open_session(session, settings, row, versions, body, request, ip)
    raise row


def _open_session(
    session: Session,
    settings: Settings,
    row: EmailOtp,
    versions: dict[str, str],
    body: schemas.OtpVerifyIn,
    request: Request,
    ip: str,
) -> schemas.SessionOut | schemas.ChallengeOut:
    user = session.scalar(select(User).where(User.email == row.email))
    if user is None:
        if row.payload_name is None:
            # Raising rolls back, so the code stays usable.
            raise invalid("name", "Akun belum terdaftar, isi nama untuk mendaftar")
        user = User(name=row.payload_name, email=row.email, phone=row.payload_phone)
        session.add(user)
        session.flush()
    if user.disabled_at is not None:
        raise AppError(403, "ACCOUNT_DISABLED", "Akun dinonaktifkan")
    is_admin = user.role in ADMIN_ROLES
    if is_admin and client_of(request) != Client.WEB:
        raise forbidden("Akun admin hanya bisa masuk lewat web")
    _burn(session, row)
    user.email_verified_at = user.email_verified_at or now_utc()
    for document, version in versions.items():
        record_consent(session, user.id, document, version, ip)
    if is_admin:
        challenge, _ = create_session(session, user, request, SessionKind.TOTP_PENDING)
        return schemas.ChallengeOut(challenge=challenge)
    token, expires_at = create_session(session, user, request, SessionKind.USER, body.device_name)
    session.flush()
    return schemas.SessionOut(token=token, expires_at=expires_at, user=me(session, settings, user))


def _pending_challenge(session: Session, token_hash: str) -> tuple[AuthSession, User]:
    row = session.execute(
        select(AuthSession, User)
        .join(User, User.id == AuthSession.user_id)
        .where(
            AuthSession.token_hash == token_hash,
            AuthSession.kind == SessionKind.TOTP_PENDING,
            AuthSession.expires_at > now_utc(),
        )
    ).first()
    if row is None:
        raise AppError(401, "UNAUTHENTICATED", "Sesi verifikasi berakhir, silakan masuk ulang")
    challenge, user = row
    if user.disabled_at is not None:
        raise AppError(403, "ACCOUNT_DISABLED", "Akun dinonaktifkan")
    if user.role not in ADMIN_ROLES:
        raise forbidden()
    return challenge, user


def _totp_step(secret: str, code: str, after: int) -> int | None:
    """The time step (+-1 around now, newer than `after`) that produced this code."""
    totp = pyotp.TOTP(secret)
    current = int(time.time()) // TOTP_STEP_SECONDS
    for step in (current - 1, current, current + 1):
        if step > after and hmac.compare_digest(totp.generate_otp(step), code):
            return step
    return None


def verify_totp(
    engine: Engine, settings: Settings, body: schemas.TotpVerifyIn, request: Request
) -> schemas.SessionOut:
    if client_of(request) != Client.WEB:
        raise forbidden("Akun admin hanya bisa masuk lewat web")
    token_hash = crypto.sha256_hex(body.challenge.encode())
    with Session(engine) as session:
        key = f"totp:{_pending_challenge(session, token_hash)[1].id}"
    # Counted before checking so parallel guesses are limited too; cleared on success,
    # which leaves only failures in the counter.
    ratelimit.hit(engine, key, TOTP_MAX_FAILURES, TOTP_WINDOW_SECONDS)
    with write_session(engine) as session:
        challenge, user = _pending_challenge(session, token_hash)
        step = None
        if user.totp_secret:
            secret = crypto.decrypt_text(settings, user.totp_secret)
            step = _totp_step(secret, body.code, user.totp_last_step or 0)
        if step is None:
            raise AppError(401, "TOTP_INVALID", "Kode autentikator salah atau sudah dipakai")
        user.totp_last_step = step
        session.delete(challenge)
        session.execute(delete(RateLimit).where(RateLimit.key == key))
        token, expires_at = create_session(
            session, user, request, SessionKind.ADMIN, body.device_name
        )
        session.flush()
        return schemas.SessionOut(
            token=token, expires_at=expires_at, user=me(session, settings, user)
        )


# --- email change -----------------------------------------------------------------------


def _require_free_email(session: Session, email: str) -> None:
    if session.scalar(select(User.id).where(User.email == email)) is not None:
        raise conflict("Email tersebut sudah dipakai")


def request_email_change(
    engine: Engine,
    settings: Settings,
    principal: Principal,
    new_email: str,
    ip: str,
) -> schemas.OtpSentOut:
    if new_email == principal.email:
        raise invalid("new_email", "Sama dengan email sekarang")
    # Also throttles probing which addresses have an account.
    ratelimit.hit(engine, f"email-change:{principal.user_id}", 5, HOUR)
    with Session(engine) as session:
        _require_free_email(session, new_email)
    return send_codes(
        engine,
        settings,
        ip,
        [
            (principal.email, OtpPurpose.EMAIL_CHANGE_OLD),
            (new_email, OtpPurpose.EMAIL_CHANGE_NEW),
        ],
        user_id=principal.user_id,
    )


def confirm_email_change(
    engine: Engine, settings: Settings, user_id: int, body: schemas.EmailConfirmIn
) -> schemas.UserOut:
    with write_session(engine) as session:
        user = session.get_one(User, user_id)
        old = _check_code(
            session,
            settings,
            OtpPurpose.EMAIL_CHANGE_OLD,
            body.old_code,
            email=user.email,
            user_id=user.id,
        )
        if isinstance(old, EmailOtp):
            new = _check_code(
                session, settings, OtpPurpose.EMAIL_CHANGE_NEW, body.new_code, user_id=user.id
            )
            if isinstance(new, EmailOtp):
                return _apply_email_change(session, settings, user, old, new)
            old = new
    raise old


def _apply_email_change(
    session: Session, settings: Settings, user: User, old: EmailOtp, new: EmailOtp
) -> schemas.UserOut:
    _require_free_email(session, new.email)
    _burn(session, old)
    _burn(session, new)
    mail.enqueue(
        session,
        user.email,
        "email_changed",
        "Email akun Forbis Anda diganti",
        f"Email akun Anda diganti menjadi {new.email}. Semua perangkat telah keluar. "
        f"Bila bukan Anda, segera hubungi {settings.contact_email}.",
    )
    user.email = new.email
    user.email_verified_at = now_utc()
    business = session.scalar(select(Business).where(Business.owner_id == user.id))
    if business is not None:
        rules.hold_payouts(business)
    revoke_sessions(session, user.id)
    session.flush()
    return schemas.UserOut(user=me(session, settings, user))
