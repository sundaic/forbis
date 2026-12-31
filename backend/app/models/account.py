from datetime import datetime

from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import (
    Client,
    ConsentDoc,
    FileKind,
    OtpPurpose,
    Role,
    SessionKind,
)
from app.models.base import Base, Created, Timestamps, fk, one_of


class User(Timestamps, Base):
    __tablename__ = "users"
    __table_args__ = (one_of("role", Role),)

    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    role: Mapped[str] = mapped_column(String(20), default=Role.USER)
    totp_secret: Mapped[str | None]  # encrypted
    totp_last_step: Mapped[int | None]
    address: Mapped[str | None] = mapped_column(String(500))
    city: Mapped[str | None] = mapped_column(String(100))
    postal_code: Mapped[str | None] = mapped_column(String(10))
    email_verified_at: Mapped[datetime | None]
    disabled_at: Mapped[datetime | None]


class AuthSession(Created, Base):
    __tablename__ = "sessions"
    __table_args__ = (one_of("kind", SessionKind), one_of("client", Client))

    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(fk("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    client: Mapped[str] = mapped_column(String(10), default=Client.WEB)
    device_name: Mapped[str | None] = mapped_column(String(100))
    expires_at: Mapped[datetime]
    absolute_expires_at: Mapped[datetime]
    last_seen_at: Mapped[datetime]
    ip: Mapped[str] = mapped_column(String(45))
    user_agent: Mapped[str] = mapped_column(String(300), default="")


class EmailOtp(Created, Base):
    __tablename__ = "email_otps"
    __table_args__ = (one_of("purpose", OtpPurpose), Index(None, "email", "purpose"))

    email: Mapped[str] = mapped_column(String(254))
    user_id: Mapped[int | None] = mapped_column(fk("users.id"))
    purpose: Mapped[str] = mapped_column(String(20))
    code_hmac: Mapped[str] = mapped_column(String(64))
    payload_name: Mapped[str | None] = mapped_column(String(100))
    payload_phone: Mapped[str | None] = mapped_column(String(20))
    expires_at: Mapped[datetime]
    attempts: Mapped[int] = mapped_column(default=0)
    used_at: Mapped[datetime | None]


class UserConsent(Created, Base):
    __tablename__ = "user_consents"
    __table_args__ = (one_of("document", ConsentDoc), Index(None, "user_id", "document"))

    user_id: Mapped[int] = mapped_column(fk("users.id"))
    document: Mapped[str] = mapped_column(String(10))
    version: Mapped[str] = mapped_column(String(20))
    ip: Mapped[str] = mapped_column(String(45))


class StoredFile(Created, Base):
    __tablename__ = "files"
    __table_args__ = (one_of("kind", FileKind),)

    owner_id: Mapped[int] = mapped_column(fk("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(200), unique=True)  # relative to media/private dir
    mime: Mapped[str] = mapped_column(String(100))
    size: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64))
    encrypted: Mapped[bool]
