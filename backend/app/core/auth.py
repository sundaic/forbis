"""Sessions and authorization. Routes declare what they need with the dependencies below."""

import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.core.constants import (
    ADMIN_IDLE_MINUTES,
    ADMIN_SESSION_HOURS,
    TOTP_CHALLENGE_MINUTES,
    USER_SESSION_DAYS,
    USER_SESSION_MAX_DAYS,
)
from app.core.crypto import sha256_hex
from app.core.db import write_session
from app.core.deps import client_ip, get_engine
from app.core.enums import ADMIN_ROLES, BusinessStatus, Client, Role, SessionKind
from app.core.errors import AppError, forbidden
from app.core.time import now_utc
from app.models import AuthSession, Business, User

bearer = HTTPBearer(auto_error=False)
TOUCH_AFTER = timedelta(minutes=5)


@dataclass(frozen=True)
class Principal:
    user_id: int
    name: str
    email: str
    role: str
    session_id: int
    kind: str

    @property
    def is_admin(self) -> bool:
        return self.kind == SessionKind.ADMIN and self.role in ADMIN_ROLES


def client_of(request: Request) -> Client:
    return Client.ANDROID if request.headers.get("x-client") == "android" else Client.WEB


def create_session(
    session: Session,
    user: User,
    request: Request,
    kind: SessionKind,
    device_name: str | None = None,
) -> tuple[str, datetime]:
    """Returns the bearer token (never stored) and when it expires."""
    now = now_utc()
    if kind == SessionKind.USER:
        expires = now + timedelta(days=USER_SESSION_DAYS)
        absolute = now + timedelta(days=USER_SESSION_MAX_DAYS)
    else:
        lifetime = (
            timedelta(hours=ADMIN_SESSION_HOURS)
            if kind == SessionKind.ADMIN
            else timedelta(minutes=TOTP_CHALLENGE_MINUTES)
        )
        expires = absolute = now + lifetime
    token = secrets.token_urlsafe(32)
    session.add(
        AuthSession(
            token_hash=sha256_hex(token.encode()),
            user_id=user.id,
            kind=kind,
            client=client_of(request),
            device_name=device_name,
            expires_at=expires,
            absolute_expires_at=absolute,
            last_seen_at=now,
            ip=client_ip(request),
            user_agent=request.headers.get("user-agent", "")[:300],
        )
    )
    return token, expires


def revoke_sessions(session: Session, user_id: int) -> None:
    session.execute(delete(AuthSession).where(AuthSession.user_id == user_id))


def load_session(engine: Engine, token: str) -> tuple[Principal, bool] | None:
    """Returns the principal and whether the session row needs refreshing."""
    now = now_utc()
    with Session(engine) as session:
        row = session.execute(
            select(AuthSession, User)
            .join(User, User.id == AuthSession.user_id)
            .where(AuthSession.token_hash == sha256_hex(token.encode()))
        ).first()
        if row is None:
            return None
        record, user = row
        if record.kind == SessionKind.TOTP_PENDING or record.expires_at <= now:
            return None
        if record.kind == SessionKind.ADMIN and record.last_seen_at < now - timedelta(
            minutes=ADMIN_IDLE_MINUTES
        ):
            return None
        if user.disabled_at is not None:
            raise AppError(403, "ACCOUNT_DISABLED", "Akun dinonaktifkan")
        principal = Principal(user.id, user.name, user.email, user.role, record.id, record.kind)
        return principal, record.last_seen_at < now - TOUCH_AFTER


def _touch(engine: Engine, session_id: int) -> None:
    now = now_utc()
    with write_session(engine) as session:
        record = session.get(AuthSession, session_id)
        if record is None:
            return
        record.last_seen_at = now
        if record.kind == SessionKind.USER:
            record.expires_at = min(
                now + timedelta(days=USER_SESSION_DAYS), record.absolute_expires_at
            )


def optional_principal(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    engine: Annotated[Engine, Depends(get_engine)],
) -> Principal | None:
    if credentials is None:
        return None
    loaded = load_session(engine, credentials.credentials)
    if loaded is None:
        raise AppError(401, "UNAUTHENTICATED", "Sesi tidak berlaku, silakan masuk lagi")
    principal, stale = loaded
    if stale:
        _touch(engine, principal.session_id)
    return principal


def current_principal(
    principal: Annotated[Principal | None, Depends(optional_principal)],
) -> Principal:
    if principal is None:
        raise AppError(401, "UNAUTHENTICATED", "Silakan masuk terlebih dahulu")
    return principal


CurrentUser = Annotated[Principal, Depends(current_principal)]
OptionalUser = Annotated[Principal | None, Depends(optional_principal)]


def require_admin(*roles: Role) -> Callable[[Principal], Principal]:
    """Any admin when no role is given; superadmin always passes."""

    def dependency(principal: CurrentUser) -> Principal:
        if not principal.is_admin or (
            roles and principal.role != Role.SUPERADMIN and principal.role not in roles
        ):
            raise forbidden()
        return principal

    return dependency


AnyAdmin = Annotated[Principal, Depends(require_admin())]
Verifier = Annotated[Principal, Depends(require_admin(Role.VERIFIKATOR))]
Finance = Annotated[Principal, Depends(require_admin(Role.KEUANGAN))]
SuperAdmin = Annotated[Principal, Depends(require_admin(Role.SUPERADMIN))]


def business_of(session: Session, user_id: int, *statuses: BusinessStatus) -> Business:
    """The caller's own business, only in the listed states."""
    business = session.scalar(select(Business).where(Business.owner_id == user_id))
    if business is None or (statuses and business.status not in statuses):
        raise forbidden("Fitur ini tidak tersedia untuk status usaha Anda")
    return business
