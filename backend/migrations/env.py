from typing import Any, Literal

from alembic import context
from alembic.autogenerate.api import AutogenContext

from app.core.config import get_settings
from app.core.db import UTCDateTime, make_engine
from app.models import Base


def render_item(kind: str, obj: Any, autogen_context: AutogenContext) -> str | Literal[False]:
    # Migrations must not import application types.
    if kind == "type" and isinstance(obj, UTCDateTime):
        return "sa.DateTime()"
    return False


# Foreign keys are off so batch mode can rebuild tables; they are verified before commit.
engine = make_engine(get_settings().database_url, foreign_keys=False)

with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,
        compare_type=True,
        transactional_ddl=True,
        render_item=render_item,
    )
    with context.begin_transaction():
        context.run_migrations()
        if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
            raise RuntimeError("Migrasi meninggalkan foreign key rusak; dibatalkan")

engine.dispose()
