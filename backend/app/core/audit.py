from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import mail
from app.core.config import Settings
from app.models import AdminAlert, AuditLog


def audit(
    session: Session,
    actor_id: int | None,
    action: str,
    target: str,
    detail: dict[str, Any] | None = None,
    ip: str | None = None,
) -> None:
    session.add(AuditLog(actor_id=actor_id, action=action, target=target, detail=detail, ip=ip))


def alert(
    session: Session, settings: Settings, key: str, message: str, severity: str = "high"
) -> None:
    """One open alert per key; emails the admin only when it is first raised."""
    open_alert = session.scalar(
        select(AdminAlert.id).where(AdminAlert.key == key, AdminAlert.acknowledged_at.is_(None))
    )
    if open_alert is not None:
        return
    session.add(AdminAlert(key=key, severity=severity, message=message[:500]))
    session.flush()
    mail.enqueue(session, settings.admin_alert_email, "admin_alert", f"[Forbis] {key}", message)
