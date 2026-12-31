"""Catches up payments whose webhook never arrived."""

import logging
from datetime import timedelta

from sqlalchemy import Engine, and_, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import PaymentStatus
from app.core.time import now_utc
from app.jobs import Job
from app.models import Payment
from app.payment import buatqris, service

log = logging.getLogger("forbis")
EXPIRED_LOOKBACK = timedelta(hours=24)
BATCH = 100


def check_outstanding(engine: Engine, settings: Settings) -> None:
    with write_session(engine) as session:
        service.expire_stale(session, Payment.transaction_id.is_(None))
    with Session(engine) as session:
        payment_ids = session.scalars(
            select(Payment.id)
            .where(
                Payment.transaction_id.is_not(None),
                or_(
                    Payment.status == PaymentStatus.PENDING,
                    and_(
                        Payment.status == PaymentStatus.EXPIRED,
                        Payment.expired_at > now_utc() - EXPIRED_LOOKBACK,
                    ),
                ),
            )
            # Least recently checked first (never checked sorts first), so none starves.
            .order_by(Payment.last_checked_at, Payment.id)
            .limit(BATCH)
        ).all()
    for payment_id in payment_ids:
        try:
            service.check(engine, settings, payment_id)
        except buatqris.ProviderError as error:
            log.warning("payment %s: %s", payment_id, error)


JOBS: list[Job] = [Job("payment_check", 300, check_outstanding)]
