"""add is_deleted and deleted_at to tasks

Revision ID: 002
Revises: 001
Create Date: 2026-05-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS is_deleted BOOLEAN NOT NULL DEFAULT false"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_tasks_is_deleted ON tasks (is_deleted)"
    )
    op.execute(
        "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ DEFAULT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_tasks_is_deleted")
    op.execute("ALTER TABLE tasks DROP COLUMN IF EXISTS deleted_at")
    op.execute("ALTER TABLE tasks DROP COLUMN IF EXISTS is_deleted")
