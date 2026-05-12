"""add timing statuses to task_status enum

Revision ID: 005
Revises: 004
Create Date: 2026-05-05
"""

from alembic import op

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TYPE taskstatus ADD VALUE IF NOT EXISTS 'timing'")
    op.execute("ALTER TYPE taskstatus ADD VALUE IF NOT EXISTS 'timing_proofreading'")


def downgrade():
    # PostgreSQL does not support removing enum values
    pass
