from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.db import write_session


def get_engine(request: Request) -> Engine:
    engine: Engine = request.app.state.engine
    return engine


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _read(engine: Annotated[Engine, Depends(get_engine)]) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


def _write(engine: Annotated[Engine, Depends(get_engine)]) -> Iterator[Session]:
    with write_session(engine) as session:
        yield session


# Read-only queries.
Db = Annotated[Session, Depends(_read)]
# One write transaction, committed before the response is sent. Never call an external service
# while holding it: take the engine and open `write_session` around the database work instead.
Write = Annotated[Session, Depends(_write, scope="function")]
EngineDep = Annotated[Engine, Depends(get_engine)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]


def client_ip(request: Request) -> str:
    # Set by Caddy (overwriting whatever the client sent) or by the SvelteKit server.
    forwarded = request.headers.get("x-client-ip", "")
    if forwarded:
        return forwarded[:45]
    return request.client.host if request.client else "unknown"


ClientIp = Annotated[str, Depends(client_ip)]
