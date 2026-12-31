"""Single background process: `python -m app.jobs` (or `--once`).

Each module exposes `JOBS` in its own `jobs.py`. A job takes a database lock and records a
heartbeat, so overlapping processes never do the work twice. Jobs must be safe to re-run.
"""

import logging
import smtplib
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import Engine, delete, select
from sqlalchemy.orm import Session

from app.core import mail
from app.core.audit import alert
from app.core.config import Settings, get_settings
from app.core.db import make_engine, write_session
from app.core.files import disk_path
from app.core.time import now_utc
from app.models import (
    AgreementDocument,
    AuthSession,
    Business,
    Disbursement,
    DisputeMessage,
    EmailOtp,
    EmailOutbox,
    JobState,
    PaymentProof,
    Payout,
    ProductImage,
    RateLimit,
    Refund,
    SellerIdentity,
    StoredFile,
    TicketMessage,
)

log = logging.getLogger("forbis")
MAX_ATTEMPTS = 5
RETRY_MINUTES = (1, 5, 30, 120)
FILE_REFERENCES = (
    Business.logo_file_id,
    SellerIdentity.ktp_file_id,
    SellerIdentity.selfie_file_id,
    AgreementDocument.file_id,
    ProductImage.file_id,
    PaymentProof.file_id,
    Payout.proof_file_id,
    Refund.proof_file_id,
    Disbursement.proof_file_id,
    Disbursement.public_proof_file_id,
    DisputeMessage.file_id,
    TicketMessage.file_id,
)


@dataclass(frozen=True)
class Job:
    name: str
    interval_seconds: int
    run: Callable[[Engine, Settings], None]


def send_outbox(engine: Engine, settings: Settings) -> None:
    with Session(engine) as session:
        pending = session.scalars(
            select(EmailOutbox)
            .where(
                EmailOutbox.sent_at.is_(None),
                EmailOutbox.attempts < MAX_ATTEMPTS,
                EmailOutbox.next_attempt_at <= now_utc(),
            )
            .order_by(EmailOutbox.id)
            .limit(50)
        ).all()
    for message in pending:
        error: str | None = None
        permanent = False
        try:
            mail.deliver(settings, message.to, message.subject, message.body)
        except (OSError, smtplib.SMTPException) as failure:
            error = type(failure).__name__
            permanent = getattr(failure, "smtp_code", 0) >= 500
        with write_session(engine) as session:
            row = session.get_one(EmailOutbox, message.id)
            if error is None:
                row.sent_at = now_utc()
                continue
            row.attempts = MAX_ATTEMPTS if permanent else row.attempts + 1
            row.last_error = error
            wait = RETRY_MINUTES[min(row.attempts - 1, len(RETRY_MINUTES) - 1)]
            row.next_attempt_at = now_utc() + timedelta(minutes=wait)
            if row.attempts >= MAX_ATTEMPTS:
                alert(session, settings, "email_failed", f"Email #{row.id} gagal dikirim: {error}")


def _delete_orphan_files(engine: Engine, settings: Settings) -> None:
    cutoff = now_utc() - timedelta(hours=24)
    with write_session(engine) as session:
        statement = select(StoredFile).where(StoredFile.created_at < cutoff)
        for column in FILE_REFERENCES:
            statement = statement.where(
                StoredFile.id.not_in(select(column).where(column.is_not(None)))
            )
        orphans = session.scalars(statement).all()
        for stored in orphans:
            session.delete(stored)
    for stored in orphans:
        disk_path(settings, stored).unlink(missing_ok=True)


def cleanup(engine: Engine, settings: Settings) -> None:
    now = now_utc()
    with write_session(engine) as session:
        session.execute(delete(AuthSession).where(AuthSession.expires_at < now))
        session.execute(delete(EmailOtp).where(EmailOtp.expires_at < now - timedelta(days=1)))
        session.execute(
            delete(RateLimit).where(RateLimit.window_start < int(now.timestamp()) - 172_800)
        )
        session.execute(
            delete(EmailOutbox).where(EmailOutbox.created_at < now - timedelta(days=30))
        )
    _delete_orphan_files(engine, settings)
    # A checkpoint cannot run inside a transaction, so use the driver connection directly.
    raw = engine.raw_connection()
    try:
        raw.cursor().execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        raw.close()


def all_jobs() -> list[Job]:
    from app.business.jobs import JOBS as business_jobs
    from app.ledger.jobs import JOBS as ledger_jobs
    from app.order.jobs import JOBS as order_jobs
    from app.payment.jobs import JOBS as payment_jobs
    from app.support.jobs import JOBS as support_jobs

    core = [Job("email_outbox", 10, send_outbox), Job("cleanup", 86_400, cleanup)]
    return core + business_jobs + order_jobs + payment_jobs + ledger_jobs + support_jobs


def run_job(engine: Engine, settings: Settings, job: Job, *, force: bool = False) -> bool:
    """Returns False when another process holds the job or it is not due yet."""
    now = now_utc()
    with write_session(engine) as session:
        state = session.get(JobState, job.name)
        if state is None:
            state = JobState(name=job.name)
            session.add(state)
        if state.locked_until is not None and state.locked_until > now:
            return False
        due = state.last_tick_at is None or now - state.last_tick_at >= timedelta(
            seconds=job.interval_seconds
        )
        if not (force or due):
            return False
        state.locked_until = now + timedelta(seconds=max(job.interval_seconds * 2, 300))
    error: str | None = None
    try:
        job.run(engine, settings)
    except Exception as failure:  # one broken job must not stop the others
        log.exception("job %s failed", job.name)
        error = type(failure).__name__
    with write_session(engine) as session:
        state = session.get_one(JobState, job.name)
        state.locked_until = None
        state.last_tick_at = now_utc()
        state.last_error = error
        if error:
            alert(session, settings, f"job_failed:{job.name}", f"Job {job.name} gagal: {error}")
    return True


def stale_jobs(engine: Engine) -> list[str]:
    """Jobs that have not finished within three intervals."""
    with Session(engine) as session:
        states = {state.name: state for state in session.scalars(select(JobState))}
    now = now_utc()
    stale = []
    for job in all_jobs():
        state = states.get(job.name)
        allowed = timedelta(seconds=max(job.interval_seconds * 3, 120))
        if state is None or state.last_tick_at is None or now - state.last_tick_at > allowed:
            stale.append(job.name)
    return stale


def main() -> None:
    logging.basicConfig(format="%(message)s", level=logging.INFO)
    settings = get_settings()
    engine = make_engine(settings.database_url)
    once = "--once" in sys.argv[1:]
    while True:
        for job in all_jobs():
            run_job(engine, settings, job, force=once)
        if once:
            return
        time.sleep(5)


if __name__ == "__main__":
    main()
