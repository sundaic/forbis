from datetime import date, datetime, time
from typing import Annotated, Any

from fastapi import Query
from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints
from sqlalchemy import Select, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.time import WIB


class Envelope[T](BaseModel):
    data: T
    meta: None = None


class PageMeta(BaseModel):
    page: int
    per_page: int
    total: int


class Page[T](BaseModel):
    data: list[T]
    meta: PageMeta


class Ok(BaseModel):
    ok: bool = True


class Input(BaseModel):
    """Base for request bodies: unknown fields are rejected, strings are trimmed."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Output(BaseModel):
    """Base for response models built straight from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


def _normalize_phone(value: str) -> str:
    digits = value.replace(" ", "").replace("-", "")
    if digits.startswith("+62"):
        digits = digits[3:]
    elif digits.startswith("62"):
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = digits[1:]
    if not (digits.isascii() and digits.isdigit() and 8 <= len(digits) <= 13):
        raise ValueError("Nomor HP tidak valid")
    return f"+62{digits}"


Phone = Annotated[str, AfterValidator(_normalize_phone)]
Name = Annotated[str, StringConstraints(min_length=2, max_length=100)]
Reason = Annotated[str, StringConstraints(min_length=3, max_length=500)]
Money = Annotated[int, "rupiah"]


class PageQuery:
    def __init__(
        self,
        page: Annotated[int, Query(ge=1, le=100_000)] = 1,
        per_page: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> None:
        self.page = page
        self.per_page = per_page


def paginate(
    session: Session, statement: Select[Any], query: PageQuery
) -> tuple[list[Any], PageMeta]:
    """`statement` must already have a deterministic ORDER BY. Returns ORM rows of one entity."""
    total = session.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    rows = session.scalars(
        statement.limit(query.per_page).offset((query.page - 1) * query.per_page)
    ).all()
    return list(rows), PageMeta(page=query.page, per_page=query.per_page, total=total or 0)


class Period:
    """`?from=&to=` as inclusive calendar days in Jakarta."""

    def __init__(
        self,
        start: Annotated[date | None, Query(alias="from")] = None,
        end: Annotated[date | None, Query(alias="to")] = None,
    ) -> None:
        self.start = start
        self.end = end

    def apply[S: Select[Any]](self, statement: S, column: InstrumentedAttribute[datetime]) -> S:
        if self.start:
            statement = statement.where(column >= datetime.combine(self.start, time(), WIB))
        if self.end:
            statement = statement.where(column <= datetime.combine(self.end, time.max, WIB))
        return statement
