from sqlalchemy import Engine, select

from app.core import app_settings
from app.core.audit import alert
from app.core.config import Settings
from app.core.db import write_session
from app.core.enums import RefundStatus
from app.core.time import add_working_days_wib, now_utc
from app.jobs import Job
from app.models import Refund

REFUND_ALERT_WORKING_DAYS = 5


def alert_overdue_refunds(engine: Engine, settings: Settings) -> None:
    now = now_utc()
    with write_session(engine) as session:
        holidays = app_settings.get(session, "holidays")
        open_refunds = session.execute(
            select(Refund.id, Refund.status, Refund.created_at)
            .where(Refund.status != RefundStatus.TERKIRIM)
            .order_by(Refund.id)
        ).all()
        for refund_id, status, created_at in open_refunds:
            if add_working_days_wib(created_at, REFUND_ALERT_WORKING_DAYS, holidays) < now:
                alert(
                    session,
                    settings,
                    f"refund_overdue:{refund_id}",
                    f"Refund #{refund_id} belum terkirim lebih dari "
                    f"{REFUND_ALERT_WORKING_DAYS} hari kerja (status {status})",
                )


JOBS: list[Job] = [Job("refund_overdue", 86_400, alert_overdue_refunds)]
