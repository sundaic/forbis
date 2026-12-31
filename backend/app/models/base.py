from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.core.time import now_utc

__all__ = ["Base", "Created", "Timestamps", "fk", "non_negative", "one_of"]


class Created:
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(default=now_utc)


class Timestamps(Created):
    updated_at: Mapped[datetime] = mapped_column(default=now_utc, onupdate=now_utc)


def fk(target: str) -> ForeignKey:
    return ForeignKey(target, ondelete="RESTRICT")


def one_of(column: str, enum: type[StrEnum]) -> CheckConstraint:
    values = ",".join(f"'{value}'" for value in enum)
    return CheckConstraint(f"{column} IN ({values})", name=column)


def non_negative(column: str) -> CheckConstraint:
    return CheckConstraint(f"{column} >= 0", name=f"{column}_non_negative")
