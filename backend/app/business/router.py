"""Seller side: application wizard, agreement, business profile and bank account."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import service as auth_service
from app.business import agreement, service
from app.business.schemas import (
    AgreementOut,
    AlumniIn,
    ApplicationOut,
    BankChangeIn,
    BankHistoryOut,
    BankIn,
    BusinessIn,
    BusinessPatch,
    DashboardOut,
    IdentityIn,
    MyBusinessOut,
    SignIn,
    SubmitIn,
)
from app.business.views import actions_for, agreement_out, application_out, my_business_out
from app.core import crypto, files, legal, rules
from app.core.audit import alert, audit
from app.core.auth import CurrentUser, Principal, business_of
from app.core.db import write_session
from app.core.deps import ClientIp, Db, EngineDep, SettingsDep, Write
from app.core.enums import BusinessStatus as B
from app.core.enums import ConsentDoc, FileKind, OtpPurpose, Party, Role
from app.core.errors import AppError, conflict, forbidden, invalid, not_found
from app.core.ratelimit import hit
from app.core.schemas import Envelope, Ok, Page, PageQuery, paginate
from app.core.time import WIB, now_utc
from app.models import (
    AgreementDocument,
    AgreementSignature,
    AgreementVersion,
    BankHistory,
    Business,
    Category,
    SellerIdentity,
    StoredFile,
)

router = APIRouter(prefix="/api/v1", tags=["mitra"])

EDITABLE = (B.DRAF, B.PERLU_PERBAIKAN, B.DITOLAK)
READ_AGREEMENT = (B.MENUNGGU_TTD, B.AKTIF, B.DITANGGUHKAN, B.BERAKHIR)
OPERATING = (B.AKTIF, B.DITANGGUHKAN, B.BERAKHIR)
NIK_ATTEMPTS_PER_DAY = 10


def _find(session: Session, user_id: int) -> Business | None:
    return session.scalar(select(Business).where(Business.owner_id == user_id))


def _require_applicant(user: Principal) -> None:
    if user.role != Role.USER:
        raise forbidden("Akun admin tidak bisa mendaftar sebagai mitra")


def _draft(session: Session, user: Principal) -> tuple[Business, SellerIdentity]:
    """The caller's business in an editable state, created by the first write."""
    _require_applicant(user)
    business = _find(session, user.user_id)
    if business is None:
        business = Business(owner_id=user.user_id)
        session.add(business)
        session.flush()
    elif business.status not in EDITABLE:
        raise forbidden("Data pendaftaran tidak bisa diubah pada status usaha ini")
    elif business.status == B.DITOLAK:
        service.move(session, business, B.DRAF, B.DITOLAK)
    identity = session.scalar(
        select(SellerIdentity).where(SellerIdentity.business_id == business.id)
    )
    if identity is None:
        identity = SellerIdentity(business_id=business.id)
        session.add(identity)
    # Any wizard step counts as activity for the 90-day identity retention.
    business.updated_at = identity.updated_at = now_utc()
    return business, identity


@router.get("/me/business/application")
def get_application(
    user: CurrentUser, session: Db, settings: SettingsDep
) -> Envelope[ApplicationOut]:
    business = _find(session, user.user_id)
    if business is None:
        raise not_found("Anda belum mendaftar sebagai mitra")
    return Envelope(data=application_out(session, settings, business))


@router.put("/me/business/application/identity")
def put_identity(
    body: IdentityIn, user: CurrentUser, engine: EngineDep, settings: SettingsDep
) -> Envelope[ApplicationOut]:
    _require_applicant(user)
    service.check_birth_date(body.birth_date)
    # Limits how many NIKs one account can probe for "already registered".
    hit(engine, f"nik:{user.user_id}", NIK_ATTEMPTS_PER_DAY, 86_400)
    hashed = service.nik_hmac(settings, body.nik)
    result: ApplicationOut | None = None
    with write_session(engine) as session:
        existing = _find(session, user.user_id)
        if service.nik_in_use(session, hashed, existing.id if existing else None):
            # Committed on purpose before the 409 below.
            alert(
                session,
                settings,
                f"nik_duplicate:{user.user_id}",
                f"Akun #{user.user_id} mencoba memakai NIK yang sudah terdaftar",
            )
        else:
            business, identity = _draft(session, user)
            files.require_own_file(
                session, body.ktp_file_id, user.user_id, FileKind.KTP, "ktp_file_id"
            )
            files.require_own_file(
                session, body.selfie_file_id, user.user_id, FileKind.SELFIE, "selfie_file_id"
            )
            identity.nik_encrypted = crypto.encrypt_text(settings, body.nik)
            identity.nik_hmac = hashed
            for field, value in body.model_dump(exclude={"nik"}).items():
                setattr(identity, field, value)
            result = application_out(session, settings, business)
    if result is None:
        raise AppError(409, "NIK_ALREADY_REGISTERED", service.NIK_TAKEN_MESSAGE)
    return Envelope(data=result)


@router.put("/me/business/application/alumni")
def put_alumni(
    body: AlumniIn, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[ApplicationOut]:
    if body.batch_year > now_utc().astimezone(WIB).year:
        raise invalid("batch_year", "Tahun angkatan tidak boleh di masa depan")
    business, identity = _draft(session, user)
    business.pesantren, business.batch_year = body.pesantren, body.batch_year
    identity.reference_name = body.reference_name
    identity.reference_phone = body.reference_phone
    return Envelope(data=application_out(session, settings, business))


def _require_category(session: Session, category_id: int) -> None:
    if session.get(Category, category_id) is None:
        raise invalid("category_id", "Kategori tidak ditemukan")


def _require_logo(session: Session, file_id: int | None, user_id: int) -> None:
    if file_id is not None:
        files.require_own_file(session, file_id, user_id, FileKind.LOGO, "logo_file_id")


@router.put("/me/business/application/business")
def put_business(
    body: BusinessIn, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[ApplicationOut]:
    business, _ = _draft(session, user)
    _require_category(session, body.category_id)
    _require_logo(session, body.logo_file_id, user.user_id)
    for field, value in body.model_dump(exclude={"nib", "halal_cert_no"}).items():
        setattr(business, field, value)
    service.set_nib(business, body.nib)
    service.set_halal(business, body.halal_cert_no)
    return Envelope(data=application_out(session, settings, business))


@router.put("/me/business/application/bank")
def put_bank(
    body: BankIn, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[ApplicationOut]:
    business, _ = _draft(session, user)
    for field, value in body.model_dump().items():
        setattr(business, field, value)
    return Envelope(data=application_out(session, settings, business))


@router.delete("/me/business/application")
def delete_application(user: CurrentUser, engine: EngineDep, settings: SettingsDep) -> Envelope[Ok]:
    with write_session(engine) as session:
        business = _find(session, user.user_id)
        if business is None:
            return Envelope(data=Ok())
        if business.status not in (B.DRAF, B.DITOLAK):
            raise forbidden("Pendaftaran ini tidak bisa dihapus")
        removed = []
        identity = session.scalar(
            select(SellerIdentity).where(SellerIdentity.business_id == business.id)
        )
        if identity is not None:
            removed = service.delete_identity(session, identity)
        logo_id = business.logo_file_id
        session.delete(business)
        session.flush()
        if logo_id is not None:
            removed += service.delete_files(session, [logo_id])
        audit(session, user.user_id, "business.application_deleted", f"business:{business.id}")
    service.unlink(settings, removed)
    return Envelope(data=Ok())


REQUIRED_STEPS = {
    "identity": ("legal_name", "nik_encrypted", "birth_place", "birth_date", "address",
                 "ktp_file_id", "selfie_file_id"),
    "alumni": ("pesantren", "batch_year", "reference_name", "reference_phone"),
    "business": ("name", "category_id", "description", "city", "whatsapp"),
    "bank": ("bank_name", "bank_account", "bank_holder"),
}  # fmt: skip


def _missing(business: Business, identity: SellerIdentity) -> dict[str, list[str]]:
    missing = {}
    for step, fields in REQUIRED_STEPS.items():
        empty = [
            field
            for field in fields
            if getattr(business if hasattr(business, field) else identity, field) is None
        ]
        if empty:
            missing[step] = [f"Belum diisi: {', '.join(empty)}"]
    return missing


@router.post("/me/business/application/submit")
def submit_application(
    body: SubmitIn, user: CurrentUser, session: Write, settings: SettingsDep, ip: ClientIp
) -> Envelope[ApplicationOut]:
    _require_applicant(user)
    business = business_of(session, user.user_id)
    if business.status == B.MENUNGGU_REVIEW:
        return Envelope(data=application_out(session, settings, business))
    if business.status not in EDITABLE:
        raise forbidden("Pendaftaran tidak bisa dikirim pada status usaha ini")
    current = legal.current_versions(settings)
    accepted = {"terms": body.terms_version, "privacy": body.privacy_version}
    if accepted != current:
        raise conflict("Syarat atau kebijakan privasi sudah berubah, muat ulang halaman")
    identity = session.scalar(
        select(SellerIdentity).where(SellerIdentity.business_id == business.id)
    ) or SellerIdentity(business_id=business.id)
    if missing := _missing(business, identity):
        raise AppError(422, "VALIDATION_ERROR", "Pendaftaran belum lengkap", missing)
    assert identity.birth_date and business.name  # noqa: S101 - checked by _missing
    service.check_birth_date(identity.birth_date)
    for document in ConsentDoc:
        auth_service.record_consent(session, user.user_id, document, current[document], ip)
    now = now_utc()
    business.slug = business.slug or service.unique_slug(session, business.name)
    business.submitted_at = business.submitted_at or now
    service.set_nib(business, business.nib)
    service.move(session, business, B.MENUNGGU_REVIEW, *EDITABLE, review_notes=None)
    service.notify(
        session,
        user.user_id,
        "application_submitted",
        "Pendaftaran mitra diterima",
        "Pendaftaran Anda sedang diperiksa. Kami menargetkan jawaban dalam 3 hari kerja.",
    )
    return Envelope(data=application_out(session, settings, business))


def _latest(session: Session) -> AgreementVersion:
    version = rules.latest_agreement(session)
    if version is None:
        raise not_found("Perjanjian belum diterbitkan")
    return version


@router.get("/me/business/agreement")
def get_agreement(user: CurrentUser, session: Db, settings: SettingsDep) -> Envelope[AgreementOut]:
    business = business_of(session, user.user_id, *READ_AGREEMENT)
    return Envelope(data=agreement_out(session, settings, business, _latest(session)))


def _sign_check(session: Session, user_id: int, version_id: int) -> tuple[Business, bool]:
    """Returns the business and whether the seller already signed this version."""
    business = business_of(session, user_id, B.MENUNGGU_TTD, B.AKTIF)
    if _latest(session).id != version_id:
        raise conflict(
            "Ada versi perjanjian baru, baca ulang sebelum tanda tangan",
            "AGREEMENT_VERSION_CHANGED",
        )
    signed = any(
        row.party == Party.SELLER
        for row in agreement.signatures_of(session, version_id, business.id)
    )
    return business, signed


@router.post("/me/business/agreement/sign")
def sign_agreement(
    body: SignIn,
    request: Request,
    user: CurrentUser,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AgreementOut]:
    with Session(engine) as session:
        _, signed = _sign_check(session, user.user_id, body.version_id)
    otp_id = None
    if not signed:
        otp_id = auth_service.consume_otp(
            engine,
            settings,
            user_id=user.user_id,
            email=user.email,
            purpose=OtpPurpose.AGREEMENT_SIGN,
            code=body.otp_code,
        )
    with write_session(engine) as session:
        business, signed = _sign_check(session, user.user_id, body.version_id)
        if not signed and otp_id is not None:
            session.add(
                AgreementSignature(
                    version_id=body.version_id,
                    business_id=business.id,
                    party=Party.SELLER,
                    signer_id=user.user_id,
                    signed_name=body.signed_name,
                    checklist=list(body.checklist),
                    otp_id=otp_id,
                    ip=ip,
                    user_agent=request.headers.get("user-agent", "")[:300],
                )
            )
            session.flush()
        version = session.get_one(AgreementVersion, body.version_id)
        data = agreement_out(session, settings, business, version)
    return Envelope(data=data)


@router.get("/me/business/agreement/file", response_class=Response)
def get_agreement_file(
    user: CurrentUser, session: Db, settings: SettingsDep, version_id: int | None = None
) -> Response:
    """The latest version, or an older one this business signed. Stamped copy when uploaded."""
    business = business_of(session, user.user_id, *READ_AGREEMENT)
    latest = _latest(session)
    version = latest if version_id is None else session.get(AgreementVersion, version_id)
    if version is None:
        raise not_found()
    signed = agreement.signatures_of(session, version.id, business.id)
    if version.id != latest.id and not signed:
        raise not_found()
    document = session.scalar(
        select(AgreementDocument).where(
            AgreementDocument.version_id == version.id,
            AgreementDocument.business_id == business.id,
        )
    )
    if document is None:
        content = agreement.to_pdf(version, business.id, signed)
    else:
        content = files.read_bytes(settings, session.get_one(StoredFile, document.file_id))
    return Response(
        content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="perjanjian-{version.version}.pdf"',
            "Cache-Control": "private, no-store",
        },
    )


@router.get("/me/business")
def get_my_business(
    user: CurrentUser, session: Db, settings: SettingsDep
) -> Envelope[MyBusinessOut]:
    business = business_of(session, user.user_id, *OPERATING)
    return Envelope(data=my_business_out(session, settings, business))


@router.patch("/me/business")
def update_my_business(
    body: BusinessPatch, user: CurrentUser, session: Write, settings: SettingsDep
) -> Envelope[MyBusinessOut]:
    business = business_of(session, user.user_id, B.AKTIF)
    changes = body.model_dump(exclude_unset=True)
    if "category_id" in changes:
        _require_category(session, changes["category_id"])
    _require_logo(session, changes.get("logo_file_id"), user.user_id)
    if "nib" in changes:
        service.set_nib(business, changes.pop("nib"))
    if "halal_cert_no" in changes:
        service.set_halal(business, changes.pop("halal_cert_no"))
    for field, value in changes.items():
        setattr(business, field, value)
    return Envelope(data=my_business_out(session, settings, business))


def _same_bank(business: Business, body: BankChangeIn) -> bool:
    return (business.bank_name, business.bank_account, business.bank_holder) == (
        body.bank_name,
        body.bank_account,
        body.bank_holder,
    )


@router.patch("/me/business/bank")
def change_bank(
    body: BankChangeIn, user: CurrentUser, engine: EngineDep, settings: SettingsDep, ip: ClientIp
) -> Envelope[MyBusinessOut]:
    with Session(engine) as session:
        business = business_of(session, user.user_id, B.AKTIF)
        if _same_bank(business, body):
            return Envelope(data=my_business_out(session, settings, business))
    otp_id = auth_service.consume_otp(
        engine,
        settings,
        user_id=user.user_id,
        email=user.email,
        purpose=OtpPurpose.BANK_CHANGE,
        code=body.otp_code,
    )
    with write_session(engine) as session:
        business = business_of(session, user.user_id, B.AKTIF)
        session.add(
            BankHistory(
                business_id=business.id,
                changed_by=user.user_id,
                old_bank_name=business.bank_name,
                old_bank_account=business.bank_account,
                old_bank_holder=business.bank_holder,
                new_bank_name=body.bank_name,
                new_bank_account=body.bank_account,
                new_bank_holder=body.bank_holder,
                otp_id=otp_id,
            )
        )
        business.bank_name = body.bank_name
        business.bank_account = body.bank_account
        business.bank_holder = body.bank_holder
        rules.hold_payouts(business)
        audit(session, user.user_id, "business.bank_changed", f"business:{business.id}", ip=ip)
        service.notify(
            session,
            user.user_id,
            "bank_changed",
            "Rekening pencairan diganti",
            f"Rekening pencairan diganti ke {body.bank_name} berakhiran "
            f"{body.bank_account[-4:]}. Pencairan ditahan 72 jam. "
            "Bila ini bukan Anda, segera hubungi kami.",
        )
        data = my_business_out(session, settings, business)
    return Envelope(data=data)


@router.get("/me/business/bank/history")
def get_bank_history(
    user: CurrentUser, session: Db, query: Annotated[PageQuery, Depends()]
) -> Page[BankHistoryOut]:
    business = business_of(session, user.user_id, *OPERATING)
    rows, meta = paginate(
        session,
        select(BankHistory)
        .where(BankHistory.business_id == business.id)
        .order_by(BankHistory.created_at.desc(), BankHistory.id.desc()),
        query,
    )
    return Page(data=[BankHistoryOut.model_validate(row) for row in rows], meta=meta)


@router.get("/me/business/dashboard")
def get_dashboard(user: CurrentUser, session: Db) -> Envelope[DashboardOut]:
    business = business_of(session, user.user_id, B.AKTIF, B.DITANGGUHKAN)
    return Envelope(
        data=DashboardOut(
            status=business.status,
            is_open=business.is_open,
            actions=actions_for(session, business),
        )
    )


@router.post("/me/business/close")
def close_business(
    user: CurrentUser, session: Write, settings: SettingsDep, ip: ClientIp
) -> Envelope[MyBusinessOut]:
    business = business_of(session, user.user_id, B.AKTIF, B.BERAKHIR)
    if business.status == B.AKTIF:
        if found := rules.business_obligations(session, business.id):
            raise AppError(
                409,
                "ACCOUNT_HAS_OBLIGATIONS",
                "Usaha belum bisa ditutup: " + ", ".join(found),
                {"obligations": found},
            )
        service.end_business(session, business, user.user_id, B.AKTIF, ip=ip)
    return Envelope(data=my_business_out(session, settings, business))
