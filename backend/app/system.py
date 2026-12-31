import shutil
from pathlib import Path

from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import BACKEND_DIR
from app.core.schemas import Envelope

MIN_FREE_DISK_RATIO = 0.1
MIGRATION_HEADS = frozenset(ScriptDirectory(str(BACKEND_DIR / "migrations")).get_heads())

router = APIRouter(tags=["system"])


class Health(BaseModel):
    status: str


class Readiness(BaseModel):
    db: bool
    migration_current: bool
    disk_ok: bool


@router.get("/healthz")
def healthz() -> Envelope[Health]:
    return Envelope(data=Health(status="ok"))


def check_readiness(engine: Engine) -> Readiness:
    db, migration_current = True, False
    try:
        with engine.connect() as connection:
            current = MigrationContext.configure(connection).get_current_heads()
        migration_current = frozenset(current) == MIGRATION_HEADS
    except SQLAlchemyError:
        db = False
    usage = shutil.disk_usage(Path(engine.url.database or ".").parent)
    return Readiness(
        db=db,
        migration_current=migration_current,
        disk_ok=usage.free / usage.total > MIN_FREE_DISK_RATIO,
    )


@router.get("/readyz", responses={503: {"model": Envelope[Readiness]}})
def readyz(request: Request, response: Response) -> Envelope[Readiness]:
    state = check_readiness(request.app.state.engine)
    if not (state.db and state.migration_current and state.disk_ok):
        response.status_code = 503
    return Envelope(data=state)
