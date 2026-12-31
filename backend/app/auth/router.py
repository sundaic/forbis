from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from sqlalchemy import delete, select

from app.auth import schemas, service
from app.core import legal
from app.core.auth import CurrentUser, revoke_sessions
from app.core.deps import ClientIp, Db, EngineDep, SettingsDep, Write
from app.core.enums import OtpPurpose, SessionKind
from app.core.errors import invalid, not_found
from app.core.schemas import Envelope, Ok, Page, PageQuery, paginate
from app.core.time import now_utc
from app.models import AuthSession, User

router = APIRouter(prefix="/api/v1", tags=["auth"])

# Routes declare CurrentUser before Write: loading the session may itself write.


@router.post("/auth/otp/request")
def otp_request(
    body: schemas.OtpRequestIn, engine: EngineDep, settings: SettingsDep, ip: ClientIp
) -> Envelope[schemas.OtpSentOut]:
    sent = service.send_codes(
        engine,
        settings,
        ip,
        [(body.email, OtpPurpose.LOGIN)],
        name=body.name,
        phone=body.phone,
    )
    return Envelope(data=sent)


@router.post("/auth/otp/verify")
def otp_verify(
    body: schemas.OtpVerifyIn,
    request: Request,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[schemas.SessionOut | schemas.ChallengeOut]:
    return Envelope(data=service.sign_in(engine, settings, body, request, ip))


@router.post("/auth/totp/verify")
def totp_verify(
    body: schemas.TotpVerifyIn, request: Request, engine: EngineDep, settings: SettingsDep
) -> Envelope[schemas.SessionOut]:
    return Envelope(data=service.verify_totp(engine, settings, body, request))


@router.post("/auth/logout")
def logout(principal: CurrentUser, session: Write) -> Envelope[Ok]:
    session.execute(delete(AuthSession).where(AuthSession.id == principal.session_id))
    return Envelope(data=Ok())


@router.post("/auth/logout-all")
def logout_all(principal: CurrentUser, session: Write) -> Envelope[Ok]:
    revoke_sessions(session, principal.user_id)
    return Envelope(data=Ok())


@router.get("/me")
def me_get(principal: CurrentUser, session: Db, settings: SettingsDep) -> Envelope[schemas.MeOut]:
    return Envelope(data=service.me(session, settings, session.get_one(User, principal.user_id)))


@router.patch("/me")
def me_update(
    body: schemas.ProfileIn, principal: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[schemas.MeOut]:
    user = session.get_one(User, principal.user_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value or None)
    session.flush()
    return Envelope(data=service.me(session, settings, user))


@router.delete("/me")
def me_delete(principal: CurrentUser, session: Write) -> Envelope[Ok]:
    service.delete_account(session, session.get_one(User, principal.user_id))
    return Envelope(data=Ok())


@router.get("/me/sessions")
def sessions_list(
    principal: CurrentUser, session: Db, query: Annotated[PageQuery, Depends()]
) -> Page[schemas.DeviceOut]:
    statement = (
        select(AuthSession)
        .where(
            AuthSession.user_id == principal.user_id,
            AuthSession.kind != SessionKind.TOTP_PENDING,
            AuthSession.expires_at > now_utc(),
        )
        .order_by(AuthSession.last_seen_at.desc(), AuthSession.id.desc())
    )
    rows, meta = paginate(session, statement, query)
    devices = [
        schemas.DeviceOut(
            id=row.id,
            client=row.client,
            device_name=row.device_name,
            ip=row.ip,
            user_agent=row.user_agent,
            created_at=row.created_at,
            last_seen_at=row.last_seen_at,
            current=row.id == principal.session_id,
        )
        for row in rows
    ]
    return Page(data=devices, meta=meta)


@router.delete("/me/sessions/{session_id}")
def session_revoke(session_id: int, principal: CurrentUser, session: Write) -> Envelope[Ok]:
    record = session.get(AuthSession, session_id)
    if record is None or record.user_id != principal.user_id:
        raise not_found()
    session.delete(record)
    return Envelope(data=Ok())


@router.post("/me/otp")
def me_otp(
    body: schemas.MeOtpIn,
    principal: CurrentUser,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[schemas.OtpSentOut]:
    sent = service.send_codes(
        engine, settings, ip, [(principal.email, body.purpose)], user_id=principal.user_id
    )
    return Envelope(data=sent)


@router.post("/me/email/request")
def email_request(
    body: schemas.EmailChangeIn,
    principal: CurrentUser,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[schemas.OtpSentOut]:
    return Envelope(
        data=service.request_email_change(engine, settings, principal, body.new_email, ip)
    )


@router.post("/me/email/confirm")
def email_confirm(
    body: schemas.EmailConfirmIn,
    principal: CurrentUser,
    engine: EngineDep,
    settings: SettingsDep,
) -> Envelope[schemas.UserOut]:
    return Envelope(data=service.confirm_email_change(engine, settings, principal.user_id, body))


@router.post("/me/consents")
def consent_add(
    body: schemas.ConsentIn,
    principal: CurrentUser,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[schemas.MeOut]:
    if body.version != legal.current_versions(settings)[body.document]:
        raise invalid("version", "Versi dokumen sudah berubah, muat ulang halaman")
    service.record_consent(session, principal.user_id, body.document, body.version, ip)
    session.flush()
    return Envelope(data=service.me(session, settings, session.get_one(User, principal.user_id)))


@router.get("/legal/{name}")
def legal_get(
    name: Literal["terms", "privacy"], settings: SettingsDep
) -> Envelope[schemas.LegalOut]:
    document = legal.load(settings, name)
    return Envelope(data=schemas.LegalOut(version=document.version, content=document.content))
