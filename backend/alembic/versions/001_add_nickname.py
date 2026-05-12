"""add nickname to users

Revision ID: 001
Revises:
Create Date: 2026-05-04
"""
from typing import Sequence, Union

from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS nickname VARCHAR(50)")


def downgrade() -> None:
    op.execute("ALTER TABLE users DROP COLUMN IF EXISTS nickname")
