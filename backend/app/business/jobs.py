"""Reminders, identity retention and finalising terminations. Every job is safe to re-run."""

from datetime import datetime, timedelta

from sqlalchemy import Engine, or_, select
from sqlalchemy.orm import Session

from app.business import service
from app.core import rules
from app.core.audit import audit
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import BusinessStatus as B
from app.core.enums import Party
from app.core.time import WIB, now_utc
from app.jobs import Job
from app.models import AgreementSignature, AuditLog, Business, SellerIdentity

DRAFT_REMINDER_AFTER = timedelta(hours=24)
IDENTITY_RETENTION = timedelta(days=90)
ENDED_RETENTION_MONTHS = 5 * 12
NIB_STAGES_DAYS = (7, 30)
AGREEMENT_STAGES_DAYS = (1, 7, 30)


def remind_drafts(engine: Engine, settings: Settings) -> None:
    with write_session(engine) as session:
        drafts = session.scalars(
            select(Business).where(
                Business.status == B.DRAF,
                Business.wizard_reminded_at.is_(None),
                Business.created_at < now_utc() - DRAFT_REMINDER_AFTER,
            )
        ).all()
        for business in drafts:
            business.wizard_reminded_at = now_utc()
            service.notify(
                session,
                business.owner_id,
                "draft_reminder",
                "Lanjutkan pendaftaran mitra Anda",
                "Draf pendaftaran mitra Anda masih tersimpan. Lanjutkan kapan saja di "
                f"{settings.public_base_url}.",
            )


def _remind_once(
    session: Session,
    business: Business,
    key: str,
    deadline: datetime,
    stages_days: tuple[int, ...],
    subject: str,
    text: str,
) -> None:
    """Sends the closest stage that applies, once. The audit log is the memory."""
    left = deadline - now_utc()
    stage = next((days for days in stages_days if left <= timedelta(days=days)), None)
    if stage is None or left <= timedelta(0):
        return
    action, target = f"reminder.{key}.{stage}", f"business:{business.id}"
    if session.scalar(
        select(AuditLog.id).where(AuditLog.action == action, AuditLog.target == target)
    ):
        return
    audit(session, None, action, target)
    date = deadline.astimezone(WIB).strftime("%d-%m-%Y")
    service.notify(session, business.owner_id, key, subject, f"{text}\nBatas waktu: {date}.")


def remind_nib(engine: Engine, settings: Settings) -> None:
    with write_session(engine) as session:
        businesses = session.scalars(
            select(Business).where(
                Business.status.in_((B.MENUNGGU_TTD, B.AKTIF, B.DITANGGUHKAN)),
                Business.nib.is_(None),
                Business.nib_deadline_at > now_utc(),
                Business.nib_deadline_at <= now_utc() + timedelta(days=max(NIB_STAGES_DAYS)),
            )
        ).all()
        for business in businesses:
            assert business.nib_deadline_at  # noqa: S101 - filtered above
            _remind_once(
                session,
                business,
                "nib",
                business.nib_deadline_at,
                NIB_STAGES_DAYS,
                "Segera lengkapi NIB usaha Anda",
                "Usaha Anda belum mengisi NIB. Lewat batas waktu, usaha tidak bisa menerima "
                "pesanan baru.",
            )


def remind_agreement(engine: Engine, settings: Settings) -> None:
    with write_session(engine) as session:
        version = rules.latest_agreement(session)
        if version is None or version.deadline_at is None or version.deadline_at <= now_utc():
            return
        unsigned = session.scalars(
            select(Business).where(
                Business.status == B.AKTIF,
                Business.id.not_in(
                    select(AgreementSignature.business_id).where(
                        AgreementSignature.version_id == version.id,
                        AgreementSignature.party == Party.SELLER,
                    )
                ),
            )
        ).all()
        for business in unsigned:
            _remind_once(
                session,
                business,
                f"agreement_{version.id}",
                version.deadline_at,
                AGREEMENT_STAGES_DAYS,
                "Perjanjian kemitraan versi baru",
                f"Perjanjian versi {version.version} menunggu persetujuan Anda. Tanpa "
                "persetujuan, usaha tidak menerima pesanan baru.",
            )


def _identity_expired(
    session: Session, business: Business, identity: SellerIdentity, cutoff: datetime
) -> bool:
    signed_by = set(
        session.scalars(
            select(AgreementSignature.party).where(AgreementSignature.business_id == business.id)
        )
    )
    if Party.FORBIS in signed_by:  # was an active partner
        return business.ended_at is not None and service.is_older_than(
            business.ended_at, ENDED_RETENTION_MONTHS
        )
    if business.status == B.MENUNGGU_TTD and Party.SELLER in signed_by:
        return False  # waiting for Forbis, not for the applicant
    return max(business.updated_at, identity.updated_at) < cutoff


def purge_identities(engine: Engine, settings: Settings) -> None:
    cutoff = now_utc() - IDENTITY_RETENTION
    removed = []
    with write_session(engine) as session:
        rows = session.execute(
            select(SellerIdentity, Business)
            .join(Business, Business.id == SellerIdentity.business_id)
            .where(
                Business.status.in_(
                    (B.DRAF, B.PERLU_PERBAIKAN, B.DITOLAK, B.MENUNGGU_TTD, B.BERAKHIR)
                ),
                or_(Business.updated_at < cutoff, Business.ended_at.is_not(None)),
            )
            .order_by(Business.id)
        ).all()
        for identity, business in rows:
            if not _identity_expired(session, business, identity, cutoff):
                continue
            if business.status == B.MENUNGGU_TTD:
                # Without identity data the approval no longer stands.
                service.move(session, business, B.DRAF, B.MENUNGGU_TTD)
            removed += service.delete_identity(session, identity)
            audit(session, None, "identity.purged", f"business:{business.id}")
    service.unlink(settings, removed)


def finalize_terminations(engine: Engine, settings: Settings) -> None:
    with write_session(engine) as session:
        pending = session.scalars(
            select(Business).where(
                Business.status == B.DITANGGUHKAN,
                Business.termination_requested_at.is_not(None),
            )
        ).all()
        for business in pending:
            service.finalize_termination(session, business)


JOBS: list[Job] = [
    Job("business_draft_reminder", 3_600, remind_drafts),
    Job("business_nib_reminder", 86_400, remind_nib),
    Job("business_agreement_reminder", 86_400, remind_agreement),
    Job("business_identity_retention", 86_400, purge_identities),
    Job("business_termination", 3_600, finalize_terminations),
]
