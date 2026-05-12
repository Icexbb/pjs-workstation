"""add script task type and segment fields

Revision ID: 006
Revises: 005
Create Date: 2026-05-07
"""

from alembic import op
import sqlalchemy as sa


revision = "006"
down_revision = "005"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TYPE tasktype ADD VALUE IF NOT EXISTS 'generic'")
    op.execute("ALTER TYPE tasktype ADD VALUE IF NOT EXISTS 'script'")

    op.add_column(
        "task_segments",
        sa.Column("event_type", sa.String(20), nullable=True),
    )
    op.add_column(
        "task_segments",
        sa.Column("character_original", sa.String(100), nullable=True),
    )
    op.add_column(
        "task_segments",
        sa.Column("character_translated", sa.String(100), nullable=True),
    )
    op.add_column(
        "task_segments",
        sa.Column("close_window", sa.Boolean(), server_default="false", nullable=False),
    )


def downgrade():
    op.drop_column("task_segments", "close_window")
    op.drop_column("task_segments", "character_translated")
    op.drop_column("task_segments", "character_original")
    op.drop_column("task_segments", "event_type")
