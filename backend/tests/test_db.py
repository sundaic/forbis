import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta, timezone

import pytest
from pydantic import BaseModel, ValidationError
from sqlalchemy import Column, Engine, Integer, MetaData, Table, insert, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import StatementError

from app.core.db import UTCDateTime, make_engine, write_session
from app.core.time import WibDateTime

events = Table(
    "events", MetaData(), Column("id", Integer, primary_key=True), Column("at", UTCDateTime)
)


@pytest.fixture
def engine(database_url: str) -> Iterator[Engine]:
    engine = make_engine(database_url)
    events.create(engine)
    yield engine
    engine.dispose()


def test_every_connection_gets_the_pragmas(engine: Engine) -> None:
    with engine.connect() as connection:
        values = [
            connection.execute(text(f"PRAGMA {name}")).scalar()
            for name in ("journal_mode", "synchronous", "busy_timeout", "foreign_keys")
        ]

    assert values == ["wal", 2, 5000, 1]


def test_datetimes_round_trip_as_utc(engine: Engine) -> None:
    jakarta = datetime(2026, 1, 1, 7, 0, tzinfo=timezone(timedelta(hours=7)))

    with write_session(engine) as session:
        session.execute(insert(events).values(at=jakarta))

    with engine.connect() as connection:
        stored = connection.execute(select(events.c.at)).scalar_one()
    assert stored == datetime(2026, 1, 1, 0, 0, tzinfo=UTC)


def test_naive_datetime_is_rejected(engine: Engine) -> None:
    with pytest.raises(StatementError, match="zona waktu"), write_session(engine) as session:
        session.execute(insert(events).values(at=datetime(2026, 1, 1)))


def test_write_session_holds_the_write_lock(engine: Engine, database_url: str) -> None:
    other = sqlite3.connect(str(make_url(database_url).database), timeout=0)

    with write_session(engine) as session:
        session.execute(select(events))
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            other.execute("BEGIN IMMEDIATE")
    other.close()


def test_write_session_rolls_back_on_error(engine: Engine) -> None:
    with pytest.raises(RuntimeError), write_session(engine) as session:
        session.execute(insert(events).values(at=datetime.now(UTC)))
        raise RuntimeError("gagal")

    with engine.connect() as connection:
        assert connection.execute(select(events)).all() == []


class Stamp(BaseModel):
    at: WibDateTime


def test_api_timestamps_are_sent_in_wib() -> None:
    stamp = Stamp(at=datetime(2026, 1, 1, 0, 0, tzinfo=UTC))

    assert stamp.model_dump(mode="json") == {"at": "2026-01-01T07:00:00+07:00"}


def test_api_rejects_naive_timestamps() -> None:
    with pytest.raises(ValidationError):
        Stamp(at=datetime(2026, 1, 1))
