"""baseline

Revision ID: 0001
Revises:
"""

revision: str = "0001"
down_revision: str | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    raise NotImplementedError("Migrasi hanya maju")
