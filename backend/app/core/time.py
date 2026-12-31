from calendar import monthrange
from collections.abc import Container
from datetime import UTC, date, datetime, timedelta
from datetime import time as clock
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, PlainSerializer

WIB = ZoneInfo("Asia/Jakarta")


def now_utc() -> datetime:
    return datetime.now(UTC)


def _end_of_wib_day(day: date) -> datetime:
    return datetime.combine(day, clock(23, 59, 59), tzinfo=WIB).astimezone(UTC)


def add_months_wib(value: datetime, months: int) -> datetime:
    """End of the same calendar day in Jakarta, `months` later (clamped to month end)."""
    local = value.astimezone(WIB).date()
    index = local.year * 12 + local.month - 1 + months
    year, month = divmod(index, 12)
    day = min(local.day, monthrange(year, month + 1)[1])
    return _end_of_wib_day(date(year, month + 1, day))


def add_working_days_wib(value: datetime, days: int, holidays: Container[str] = ()) -> datetime:
    """`holidays` holds ISO dates. Returns the end of the resulting working day in Jakarta."""
    day = value.astimezone(WIB).date()
    while days > 0:
        day += timedelta(days=1)
        if day.weekday() < 5 and day.isoformat() not in holidays:
            days -= 1
    return _end_of_wib_day(day)


def _wib_iso(value: datetime) -> str:
    return value.astimezone(WIB).isoformat()


# Use in every response schema so the API always sends +07:00.
WibDateTime = Annotated[AwareDatetime, PlainSerializer(_wib_iso, return_type=str, when_used="json")]
