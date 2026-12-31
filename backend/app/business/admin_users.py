"""Superadmin user management."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.business.admin_schemas import (
    AdminUserIn,
    AdminUserOut,
    AdminUserSummary,
    ChangeEmailIn,
    ReasonIn,
    RoleIn,
    UserBusinessOut,
    UserPatchIn,
)
from app.core import mail, rules
from app.core.audit import audit
from app.core.auth import SuperAdmin, revoke_sessions
from app.core.deps import ClientIp, Db, Write
from app.core.enums import Role
from app.core.errors import AppError, conflict, forbidden, not_found
from app.core.rules import has_marketplace_activity
from app.core.schemas import Envelope, Page, PageQuery, paginate
from app.core.time import now_utc
from app.models import AuthSession, Business, EmailOtp, User

router = APIRouter()

ANONYMIZED_PREFIX = "deleted+"


def _get(session: Session, user_id: int) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise not_found()
    return user


def _summary(user: User, business: Business | None) -> AdminUserSummary:
    return AdminUserSummary(
        id=user.id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        role=user.role,
        disabled_at=user.disabled_at,
        created_at=user.created_at,
        business=UserBusinessOut.model_validate(business) if business else None,
    )


def _detail(session: Session, user: User) -> AdminUserOut:
    session.flush()
    business = session.scalar(select(Business).where(Business.owner_id == user.id))
    sessions = session.scalar(
        select(func.count())
        .select_from(AuthSession)
        .where(AuthSession.user_id == user.id, AuthSession.expires_at > now_utc())
    )
    return AdminUserOut(
        **_summary(user, business).model_dump(),
        address=user.address,
        city=user.city,
        postal_code=user.postal_code,
        email_verified_at=user.email_verified_at,
        active_sessions=sessions or 0,
    )


def _audit(
    session: Session, actor_id: int, action: str, user: User, reason: str | None, ip: str
) -> None:
    audit(session, actor_id, action, f"user:{user.id}", {"reason": reason}, ip)


def _protect(session: Session, target: User, actor_id: int) -> None:
    """Guards demoting, disabling and anonymizing: keep a superadmin, never act on yourself."""
    if target.role == Role.SUPERADMIN and target.disabled_at is None:
        others = session.scalar(
            select(func.count())
            .select_from(User)
            .where(User.role == Role.SUPERADMIN, User.disabled_at.is_(None), User.id != target.id)
        )
        if not others:
            raise conflict("Superadmin terakhir tidak bisa diubah", "LAST_SUPERADMIN")
    if target.id == actor_id:
        raise forbidden("Anda tidak bisa melakukan ini pada akun sendiri")


@router.get("/admin/users")
def list_users(
    admin: SuperAdmin,
    session: Db,
    query: Annotated[PageQuery, Depends()],
    role: Role | None = None,
    disabled: bool | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[AdminUserSummary]:
    statement = select(User)
    if role:
        statement = statement.where(User.role == role)
    if disabled is not None:
        statement = statement.where(
            User.disabled_at.is_not(None) if disabled else User.disabled_at.is_(None)
        )
    if q:
        statement = statement.where(
            or_(User.name.icontains(q, autoescape=True), User.email.icontains(q, autoescape=True))
        )
    rows, meta = paginate(
        session, statement.order_by(User.created_at.desc(), User.id.desc()), query
    )
    businesses = {
        business.owner_id: business
        for business in session.scalars(
            select(Business).where(Business.owner_id.in_([row.id for row in rows]))
        )
    }
    return Page(data=[_summary(row, businesses.get(row.id)) for row in rows], meta=meta)


@router.get("/admin/users/{user_id}")
def get_user(user_id: int, admin: SuperAdmin, session: Db) -> Envelope[AdminUserOut]:
    return Envelope(data=_detail(session, _get(session, user_id)))


@router.post("/admin/users", status_code=201)
def create_admin_user(
    body: AdminUserIn, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[AdminUserOut]:
    if session.scalar(select(User.id).where(User.email == body.email)):
        raise conflict("Email sudah terdaftar")
    user = User(name=body.name, email=body.email, phone=body.phone, role=body.role)
    session.add(user)
    session.flush()
    _audit(session, admin.user_id, "user.admin_created", user, body.role, ip)
    mail.enqueue(
        session,
        user.email,
        "admin_invite",
        "Akun admin Forbis",
        f"Akun admin ({body.role}) sudah dibuat untuk email ini. "
        "Hubungi superadmin untuk mendaftarkan TOTP sebelum masuk.",
    )
    return Envelope(data=_detail(session, user))


@router.patch("/admin/users/{user_id}/role")
def change_role(
    user_id: int, body: RoleIn, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[AdminUserOut]:
    user = _get(session, user_id)
    if user.role != body.role:
        _protect(session, user, admin.user_id)
        if body.role != Role.USER and has_marketplace_activity(session, user.id):
            raise conflict("Akun pembeli atau penjual tidak bisa menjadi admin; buat akun baru")
        _audit(session, admin.user_id, f"user.role:{user.role}>{body.role}", user, body.reason, ip)
        user.role = body.role
        if body.role == Role.USER:
            user.totp_secret = user.totp_last_step = None
        revoke_sessions(session, user.id)
    return Envelope(data=_detail(session, user))


@router.post("/admin/users/{user_id}/disable")
def disable_user(
    user_id: int, body: ReasonIn, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[AdminUserOut]:
    user = _get(session, user_id)
    if user.disabled_at is None:
        _protect(session, user, admin.user_id)
        user.disabled_at = now_utc()
        revoke_sessions(session, user.id)
        _audit(session, admin.user_id, "user.disabled", user, body.reason, ip)
    return Envelope(data=_detail(session, user))


@router.post("/admin/users/{user_id}/enable")
def enable_user(
    user_id: int, body: ReasonIn, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[AdminUserOut]:
    user = _get(session, user_id)
    if user.email.startswith(ANONYMIZED_PREFIX):
        raise conflict("Akun yang sudah dianonimkan tidak bisa diaktifkan")
    if user.disabled_at is not None:
        user.disabled_at = None
        _audit(session, admin.user_id, "user.enabled", user, body.reason, ip)
    return Envelope(data=_detail(session, user))


@router.post("/admin/users/{user_id}/change-email")
def change_email(
    user_id: int, body: ChangeEmailIn, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[AdminUserOut]:
    user = _get(session, user_id)
    if user.email.startswith(ANONYMIZED_PREFIX):
        raise conflict("Akun sudah dianonimkan")
    old_email = user.email
    if old_email != body.new_email:
        if session.scalar(select(User.id).where(User.email == body.new_email)):
            raise conflict("Email sudah terdaftar")
        user.email = body.new_email
        user.email_verified_at = None
        for otp in session.scalars(select(EmailOtp).where(EmailOtp.email == old_email)):
            session.delete(otp)
        business = session.scalar(select(Business).where(Business.owner_id == user.id))
        if business is not None:
            rules.hold_payouts(business)
        revoke_sessions(session, user.id)
        _audit(session, admin.user_id, "user.email_changed", user, body.reason, ip)
        for address in (old_email, body.new_email):
            mail.enqueue(
                session,
                address,
                "email_changed",
                "Email akun Forbis diganti",
                "Email akun Forbis Anda diganti oleh admin. Semua sesi dicabut dan pencairan "
                "ditahan 72 jam. Bila Anda tidak memintanya, segera hubungi kami.",
            )
    return Envelope(data=_detail(session, user))


@router.patch("/admin/users/{user_id}")
def update_user(
    user_id: int, body: UserPatchIn, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[AdminUserOut]:
    user = _get(session, user_id)
    changes = body.model_dump(exclude={"reason"}, exclude_none=True)
    changes = {k: v for k, v in changes.items() if getattr(user, k) != v}
    if changes:
        for field, value in changes.items():
            setattr(user, field, value)
        _audit(session, admin.user_id, "user.updated", user, body.reason, ip)
    return Envelope(data=_detail(session, user))


@router.post("/admin/users/{user_id}/revoke-sessions")
def revoke_user_sessions(
    user_id: int, body: ReasonIn, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[AdminUserOut]:
    user = _get(session, user_id)
    revoke_sessions(session, user.id)
    _audit(session, admin.user_id, "user.sessions_revoked", user, body.reason, ip)
    return Envelope(data=_detail(session, user))


@router.post("/admin/users/{user_id}/anonymize")
def anonymize_user(
    user_id: int, body: ReasonIn, admin: SuperAdmin, session: Write, ip: ClientIp
) -> Envelope[AdminUserOut]:
    user = _get(session, user_id)
    if not user.email.startswith(ANONYMIZED_PREFIX):
        _protect(session, user, admin.user_id)
        if found := rules.account_obligations(session, user.id):
            raise AppError(
                409,
                "ACCOUNT_HAS_OBLIGATIONS",
                "Akun belum bisa dianonimkan: " + ", ".join(found),
                {"obligations": found},
            )
        rules.anonymize(session, user)
        _audit(session, admin.user_id, "user.anonymized", user, body.reason, ip)
    return Envelope(data=_detail(session, user))
