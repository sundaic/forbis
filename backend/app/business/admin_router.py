"""Admin: partner review and lifecycle. Users and agreements are included from sibling modules."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import Engine, or_, select
from sqlalchemy.orm import Session

from app.auth import service as auth_service
from app.business import admin_agreements, admin_users, agreement, service
from app.business.admin_schemas import (
    AdminBusinessOut,
    AdminBusinessSummary,
    AdminIdentityOut,
    AdminSignatureOut,
    ApproveIn,
    BusinessCorrectionIn,
    CountersignIn,
    HalalIn,
    IdentityCorrectionIn,
    OwnerOut,
    ReasonIn,
    ReviseIn,
)
from app.business.views import bank_out, logo_url
from app.core import crypto, files, rules
from app.core.audit import audit
from app.core.auth import SuperAdmin, Verifier
from app.core.config import Settings
from app.core.db import write_session
from app.core.deps import ClientIp, Db, EngineDep, SettingsDep, Write
from app.core.enums import BusinessStatus as B
from app.core.enums import OtpPurpose, Party
from app.core.errors import AppError, conflict, invalid, not_found
from app.core.schemas import Envelope, Page, PageQuery, paginate
from app.core.time import now_utc
from app.models import (
    AgreementSignature,
    Business,
    Category,
    SellerIdentity,
    StoredFile,
    User,
)

router = APIRouter(prefix="/api/v1", tags=["admin"])
router.include_router(admin_users.router)
router.include_router(admin_agreements.router)

NO_STORE = "private, no-store"


def _get(session: Session, business_id: int) -> Business:
    business = session.get(Business, business_id)
    if business is None:
        raise not_found()
    return business


def _summary(business: Business, owner: User) -> AdminBusinessSummary:
    return AdminBusinessSummary(
        id=business.id,
        status=business.status,
        name=business.name,
        slug=business.slug,
        city=business.city,
        owner=OwnerOut.model_validate(owner),
        submitted_at=business.submitted_at,
        created_at=business.created_at,
    )


def _detail(session: Session, settings: Settings, business: Business) -> AdminBusinessOut:
    session.flush()
    signatures = session.scalars(
        select(AgreementSignature)
        .where(AgreementSignature.business_id == business.id)
        .order_by(AgreementSignature.id)
    )
    return AdminBusinessOut(
        **_summary(business, session.get_one(User, business.owner_id)).model_dump(),
        category_id=business.category_id,
        description=business.description,
        whatsapp=business.whatsapp,
        logo_url=logo_url(session, settings, business),
        pesantren=business.pesantren,
        batch_year=business.batch_year,
        bank=bank_out(business),
        nib=business.nib,
        nib_verified_at=business.nib_verified_at,
        nib_deadline_at=business.nib_deadline_at,
        halal_cert_no=business.halal_cert_no,
        halal_verified_at=business.halal_verified_at,
        alumni_verified_at=business.alumni_verified_at,
        approved_at=business.approved_at,
        review_notes=business.review_notes,
        termination_requested_at=business.termination_requested_at,
        signatures=[
            AdminSignatureOut(
                version_id=row.version_id, **agreement.signature_out(row).model_dump()
            )
            for row in signatures
        ],
    )


@router.get("/admin/businesses")
def list_businesses(
    admin: Verifier,
    session: Db,
    query: Annotated[PageQuery, Depends()],
    status: B | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[AdminBusinessSummary]:
    statement = select(Business).join(User, User.id == Business.owner_id)
    if status:
        statement = statement.where(Business.status == status)
    if q:
        statement = statement.where(
            or_(
                Business.name.icontains(q, autoescape=True),
                User.name.icontains(q, autoescape=True),
                User.email.icontains(q, autoescape=True),
            )
        )
    rows, meta = paginate(
        session, statement.order_by(Business.created_at.desc(), Business.id.desc()), query
    )
    owners = {
        user.id: user
        for user in session.scalars(select(User).where(User.id.in_([r.owner_id for r in rows])))
    }
    return Page(data=[_summary(row, owners[row.owner_id]) for row in rows], meta=meta)


@router.get("/admin/businesses/{business_id}")
def get_business(
    business_id: int, admin: Verifier, session: Db, settings: SettingsDep
) -> Envelope[AdminBusinessOut]:
    return Envelope(data=_detail(session, settings, _get(session, business_id)))


def _identity(session: Session, business_id: int) -> SellerIdentity:
    identity = session.scalar(
        select(SellerIdentity).where(SellerIdentity.business_id == business_id)
    )
    if identity is None:
        raise not_found("Data identitas tidak tersedia")
    return identity


def _identity_out(settings: Settings, identity: SellerIdentity) -> AdminIdentityOut:
    return AdminIdentityOut(
        legal_name=identity.legal_name,
        nik=(
            crypto.decrypt_text(settings, identity.nik_encrypted)
            if identity.nik_encrypted
            else None
        ),
        birth_place=identity.birth_place,
        birth_date=identity.birth_date,
        address=identity.address,
        reference_name=identity.reference_name,
        reference_phone=identity.reference_phone,
        has_ktp=identity.ktp_file_id is not None,
        has_selfie=identity.selfie_file_id is not None,
    )


def _record_view(engine: Engine, actor_id: int, action: str, business_id: int, ip: str) -> None:
    with write_session(engine) as session:
        audit(session, actor_id, action, f"business:{business_id}", ip=ip)


@router.get("/admin/businesses/{business_id}/identity")
def get_identity(
    business_id: int,
    admin: Verifier,
    session: Db,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
    response: Response,
) -> Envelope[AdminIdentityOut]:
    data = _identity_out(settings, _identity(session, business_id))
    _record_view(engine, admin.user_id, "identity.viewed", business_id, ip)
    response.headers["Cache-Control"] = NO_STORE
    return Envelope(data=data)


@router.get("/admin/businesses/{business_id}/identity/files/{kind}", response_class=Response)
def get_identity_file(
    business_id: int,
    kind: Literal["ktp", "selfie"],
    admin: Verifier,
    session: Db,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
) -> Response:
    identity = _identity(session, business_id)
    file_id = identity.ktp_file_id if kind == "ktp" else identity.selfie_file_id
    stored = session.get(StoredFile, file_id) if file_id else None
    if stored is None:
        raise not_found("Berkas tidak tersedia")
    _record_view(engine, admin.user_id, f"identity.{kind}_viewed", business_id, ip)
    return Response(
        files.read_bytes(settings, stored),
        media_type=stored.mime,
        headers={
            "Content-Disposition": f'attachment; filename="{kind}-{business_id}"',
            "Cache-Control": NO_STORE,
        },
    )


def _decide(
    session: Session,
    settings: Settings,
    business: Business,
    actor_id: int,
    ip: str,
    *,
    action: str,
    to: B,
    subject: str,
    text: str,
    **values: object,
) -> AdminBusinessOut:
    """A review decision; repeating one already applied returns the current state."""
    if business.status != to:
        service.move(session, business, to, B.MENUNGGU_REVIEW, **values)
        audit(session, actor_id, action, f"business:{business.id}", ip=ip)
        service.notify(session, business.owner_id, action, subject, text)
    return _detail(session, settings, business)


@router.post("/admin/businesses/{business_id}/revise")
def revise_business(
    business_id: int,
    body: ReviseIn,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    notes = dict(body.notes)
    return Envelope(
        data=_decide(
            session,
            settings,
            _get(session, business_id),
            admin.user_id,
            ip,
            action="business.revision_requested",
            to=B.PERLU_PERBAIKAN,
            subject="Pendaftaran mitra perlu diperbaiki",
            text="Mohon perbaiki pendaftaran Anda:\n"
            + "\n".join(f"- {step}: {note}" for step, note in notes.items()),
            review_notes=notes,
        )
    )


@router.post("/admin/businesses/{business_id}/approve")
def approve_business(
    business_id: int,
    body: ApproveIn,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    now = now_utc()
    return Envelope(
        data=_decide(
            session,
            settings,
            _get(session, business_id),
            admin.user_id,
            ip,
            action="business.approved",
            to=B.MENUNGGU_TTD,
            subject="Pendaftaran mitra disetujui",
            text="Pendaftaran Anda disetujui. Baca dan tanda tangani perjanjian kemitraan "
            "di akun Anda untuk mengaktifkan usaha.",
            approved_at=now,
            alumni_verified_at=now if body.alumni_verified else None,
            review_notes=None,
        )
    )


@router.post("/admin/businesses/{business_id}/reject")
def reject_business(
    business_id: int,
    body: ReasonIn,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    return Envelope(
        data=_decide(
            session,
            settings,
            _get(session, business_id),
            admin.user_id,
            ip,
            action="business.rejected",
            to=B.DITOLAK,
            subject="Pendaftaran mitra ditolak",
            text=f"Pendaftaran Anda belum dapat kami terima.\nAlasan: {body.reason}\n"
            "Anda boleh mendaftar ulang.",
            review_notes={"reason": body.reason},
        )
    )


@router.post("/admin/businesses/{business_id}/suspend")
def suspend_business(
    business_id: int,
    body: ReasonIn,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    business = _get(session, business_id)
    if business.status != B.DITANGGUHKAN:
        service.suspend(session, business, admin.user_id, body.reason)
        audit(
            session,
            admin.user_id,
            "business.suspended",
            f"business:{business.id}",
            {"reason": body.reason},
            ip,
        )
    return Envelope(data=_detail(session, settings, business))


@router.post("/admin/businesses/{business_id}/unsuspend")
def unsuspend_business(
    business_id: int,
    body: ReasonIn,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    business = _get(session, business_id)
    if business.status != B.AKTIF:
        if business.termination_requested_at is not None:
            raise conflict("Usaha ini sedang dalam proses pengakhiran")
        service.move(session, business, B.AKTIF, B.DITANGGUHKAN, review_notes=None)
        audit(
            session,
            admin.user_id,
            "business.unsuspended",
            f"business:{business.id}",
            {"reason": body.reason},
            ip,
        )
        service.notify(
            session,
            business.owner_id,
            "business_unsuspended",
            "Penangguhan usaha dicabut",
            f"Usaha {business.name} sudah aktif kembali.",
        )
    return Envelope(data=_detail(session, settings, business))


@router.post("/admin/businesses/{business_id}/terminate")
def terminate_business(
    business_id: int,
    body: ReasonIn,
    admin: SuperAdmin,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    business = _get(session, business_id)
    if business.status != B.BERAKHIR and business.termination_requested_at is None:
        if business.status == B.AKTIF:
            service.suspend(session, business, admin.user_id, body.reason)
        elif business.status != B.DITANGGUHKAN:
            raise conflict("Hanya usaha aktif atau ditangguhkan yang bisa diakhiri")
        business.termination_requested_at = now_utc()
        audit(
            session,
            admin.user_id,
            "business.termination_requested",
            f"business:{business.id}",
            {"reason": body.reason},
            ip,
        )
        service.notify(
            session,
            business.owner_id,
            "business_termination",
            "Pengakhiran kemitraan",
            f"Forbis mengakhiri kemitraan usaha {business.name}.\nAlasan: {body.reason}\n"
            "Pengakhiran berlaku setelah pesanan, komplain, dan saldo tuntas.",
        )
        session.flush()
        service.finalize_termination(session, business)
    return Envelope(data=_detail(session, settings, business))


@router.post("/admin/businesses/{business_id}/verify-nib")
def verify_nib(
    business_id: int, admin: Verifier, session: Write, settings: SettingsDep, ip: ClientIp
) -> Envelope[AdminBusinessOut]:
    business = _get(session, business_id)
    if business.nib is None:
        raise conflict("Usaha ini belum mengisi NIB")
    if business.nib_verified_at is None:
        business.nib_verified_at = now_utc()
        audit(session, admin.user_id, "business.nib_verified", f"business:{business.id}", ip=ip)
    return Envelope(data=_detail(session, settings, business))


@router.post("/admin/businesses/{business_id}/verify-halal")
def verify_halal(
    business_id: int,
    body: HalalIn,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    business = _get(session, business_id)
    if business.halal_cert_no is None:
        raise conflict("Usaha ini belum mengisi nomor sertifikat halal")
    if body.verified != (business.halal_verified_at is not None):
        business.halal_verified_at = now_utc() if body.verified else None
        audit(
            session,
            admin.user_id,
            "business.halal_verified" if body.verified else "business.halal_unverified",
            f"business:{business.id}",
            {"reason": body.reason},
            ip,
        )
    return Envelope(data=_detail(session, settings, business))


def _countersign_check(session: Session, business_id: int, version_id: int) -> bool:
    """True when Forbis already signed this version."""
    business = _get(session, business_id)
    if business.status not in (B.MENUNGGU_TTD, B.AKTIF, B.DITANGGUHKAN):
        raise conflict("Usaha ini tidak sedang menunggu tanda tangan")
    latest = rules.latest_agreement(session)
    if latest is None or latest.id != version_id:
        raise conflict("Ada versi perjanjian yang lebih baru", "AGREEMENT_VERSION_CHANGED")
    parties = {row.party for row in agreement.signatures_of(session, version_id, business_id)}
    if Party.SELLER not in parties:
        raise conflict("Mitra belum menandatangani versi ini")
    return Party.FORBIS in parties


@router.post("/admin/businesses/{business_id}/countersign")
def countersign_agreement(
    business_id: int,
    body: CountersignIn,
    request: Request,
    admin: SuperAdmin,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    with Session(engine) as session:
        signed = _countersign_check(session, business_id, body.version_id)
    otp_id = None
    if not signed:
        otp_id = auth_service.consume_otp(
            engine,
            settings,
            user_id=admin.user_id,
            email=admin.email,
            purpose=OtpPurpose.AGREEMENT_SIGN,
            code=body.otp_code,
        )
    with write_session(engine) as session:
        signed = _countersign_check(session, business_id, body.version_id)
        business = _get(session, business_id)
        if not signed:
            if otp_id is None:
                raise AppError(409, "CONFLICT", "Data berubah, muat ulang halaman")
            if business.category_id is None or session.get(Category, business.category_id) is None:
                raise invalid("category_id", "Usaha belum punya kategori")
            session.add(
                AgreementSignature(
                    version_id=body.version_id,
                    business_id=business.id,
                    party=Party.FORBIS,
                    signer_id=admin.user_id,
                    signed_name=body.signed_name,
                    otp_id=otp_id,
                    ip=ip,
                    user_agent=request.headers.get("user-agent", "")[:300],
                )
            )
            if business.status == B.MENUNGGU_TTD:
                service.move(session, business, B.AKTIF, B.MENUNGGU_TTD)
            audit(
                session,
                admin.user_id,
                "agreement.countersigned",
                f"business:{business.id}",
                {"version_id": body.version_id},
                ip,
            )
            service.notify(
                session,
                business.owner_id,
                "agreement_countersigned",
                "Perjanjian kemitraan sudah lengkap",
                "Kedua pihak sudah menandatangani. Unduh PDF perjanjian di akun Anda "
                f"({settings.public_base_url}).",
            )
        data = _detail(session, settings, business)
    return Envelope(data=data)


@router.patch("/admin/businesses/{business_id}")
def correct_business(
    business_id: int,
    body: BusinessCorrectionIn,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminBusinessOut]:
    business = _get(session, business_id)
    changes = body.model_dump(exclude={"reason"}, exclude_none=True)
    if "category_id" in changes and session.get(Category, changes["category_id"]) is None:
        raise invalid("category_id", "Kategori tidak ditemukan")
    changes = {k: v for k, v in changes.items() if getattr(business, k) != v}
    if changes:
        for field, value in changes.items():
            setattr(business, field, value)
        audit(
            session,
            admin.user_id,
            "business.corrected",
            f"business:{business.id}",
            {"fields": sorted(changes), "reason": body.reason},
            ip,
        )
    return Envelope(data=_detail(session, settings, business))


@router.patch("/admin/businesses/{business_id}/identity")
def correct_identity(
    business_id: int,
    body: IdentityCorrectionIn,
    admin: Verifier,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminIdentityOut]:
    business = _get(session, business_id)
    if business.status not in (B.AKTIF, B.DITANGGUHKAN):
        raise conflict("Sebelum aktif, data identitas diperbaiki oleh mitra sendiri")
    identity = _identity(session, business_id)
    changes = body.model_dump(exclude={"reason", "nik"}, exclude_none=True)
    if "birth_date" in changes:
        service.check_birth_date(changes["birth_date"])
    for field, value in changes.items():
        setattr(identity, field, value)
    changed = sorted(changes)
    if body.nik:
        hashed = service.nik_hmac(settings, body.nik)
        if service.nik_in_use(session, hashed, business_id):
            raise AppError(409, "NIK_ALREADY_REGISTERED", service.NIK_TAKEN_MESSAGE)
        identity.nik_encrypted = crypto.encrypt_text(settings, body.nik)
        identity.nik_hmac = hashed
        changed.append("nik")
    # Field names only: the audit log must not become a second copy of identity data.
    audit(
        session,
        admin.user_id,
        "identity.corrected",
        f"business:{business_id}",
        {"fields": changed, "reason": body.reason},
        ip,
    )
    session.flush()
    return Envelope(data=_identity_out(settings, identity))
