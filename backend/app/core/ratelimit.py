"""Security-relevant limits (OTP, uploads, quotas), shared by all workers through the database."""

from time import time

from sqlalchemy import Engine
from sqlalchemy.dialects.sqlite import insert

from app.core.db import write_session
from app.core.errors import AppError
from app.models import RateLimit


def hit(engine: Engine, key: str, limit: int, window_seconds: int) -> None:
    """Counts one attempt in its own transaction, so it persists even if the request fails."""
    now = int(time())
    window = now - now % window_seconds
    statement = (
        insert(RateLimit)
        .values(key=key[:200], window_start=window, count=1)
        .on_conflict_do_update(
            index_elements=["key", "window_start"], set_={"count": RateLimit.count + 1}
        )
        .returning(RateLimit.count)
    )
    with write_session(engine) as session:
        count = session.execute(statement).scalar_one()
    if count > limit:
        retry_after = window + window_seconds - now
        raise AppError(
            429,
            "RATE_LIMITED",
            "Terlalu banyak percobaan, coba lagi nanti",
            {"retry_after_seconds": retry_after},
            {"Retry-After": str(retry_after)},
        )
