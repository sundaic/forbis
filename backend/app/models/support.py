from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ReportStatus, ReportTarget, TicketKind, TicketStatus
from app.core.time import now_utc
from app.models.base import Base, Created, Timestamps, fk, one_of


class Report(Timestamps, Base):
    __tablename__ = "reports"
    __table_args__ = (one_of("target_type", ReportTarget), one_of("status", ReportStatus))

    reporter_id: Mapped[int] = mapped_column(fk("users.id"), index=True)
    target_type: Mapped[str] = mapped_column(String(10))
    target_id: Mapped[int]
    reason: Mapped[str] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(10), default=ReportStatus.BARU)
    note: Mapped[str | None] = mapped_column(String(500))


class Ticket(Timestamps, Base):
    __tablename__ = "tickets"
    __table_args__ = (one_of("kind", TicketKind), one_of("status", TicketStatus))

    user_id: Mapped[int] = mapped_column(fk("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(15))
    subject: Mapped[str] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(String(20), default=TicketStatus.BARU)
    first_response_due_at: Mapped[datetime]
    resolution_due_at: Mapped[datetime]
    first_responded_at: Mapped[datetime | None]


class TicketMessage(Created, Base):
    __tablename__ = "ticket_messages"

    ticket_id: Mapped[int] = mapped_column(fk("tickets.id"), index=True)
    author_id: Mapped[int] = mapped_column(fk("users.id"))
    body: Mapped[str] = mapped_column(Text)
    file_id: Mapped[int | None] = mapped_column(fk("files.id"))


class AppSetting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON)
    updated_by: Mapped[int | None] = mapped_column(fk("users.id"))
    updated_at: Mapped[datetime] = mapped_column(default=now_utc, onupdate=now_utc)


class RateLimit(Base):
    __tablename__ = "rate_limits"

    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    window_start: Mapped[int] = mapped_column(primary_key=True)  # unix seconds
    count: Mapped[int]


class JobState(Base):
    __tablename__ = "job_state"

    name: Mapped[str] = mapped_column(String(60), primary_key=True)
    locked_until: Mapped[datetime | None]
    last_tick_at: Mapped[datetime | None]
    last_error: Mapped[str | None] = mapped_column(String(500))


class AdminAlert(Created, Base):
    __tablename__ = "admin_alerts"
    __table_args__ = (
        Index(
            "uq_admin_alerts_open_key",
            "key",
            unique=True,
            sqlite_where=text("acknowledged_at IS NULL"),
        ),
    )

    key: Mapped[str] = mapped_column(String(120))
    severity: Mapped[str] = mapped_column(String(10))
    message: Mapped[str] = mapped_column(String(500))
    acknowledged_at: Mapped[datetime | None]


class EmailOutbox(Created, Base):
    __tablename__ = "email_outbox"
    __table_args__ = (Index(None, "sent_at", "next_attempt_at"),)

    to: Mapped[str] = mapped_column(String(254))
    template: Mapped[str] = mapped_column(String(60))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    sent_at: Mapped[datetime | None]
    attempts: Mapped[int] = mapped_column(default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(default=now_utc)
    last_error: Mapped[str | None] = mapped_column(String(500))


class AuditLog(Created, Base):
    __tablename__ = "audit_logs"

    actor_id: Mapped[int | None] = mapped_column(fk("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(60), index=True)
    target: Mapped[str] = mapped_column(String(80))
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    ip: Mapped[str | None] = mapped_column(String(45))
