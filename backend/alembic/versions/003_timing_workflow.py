"""timing workflow

Revision ID: 003
Revises: 002
Create Date: 2026-05-05

* User: add is_timeliner, is_timeline_proofreader
* Task: add enable_timing, enable_timing_proofreading, enable_publishing
* StageFile: new table
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── User ──────────────────────────────────────────
    op.execute(
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_timeliner BOOLEAN NOT NULL DEFAULT false"
    )
    op.execute(
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_timeline_proofreader BOOLEAN NOT NULL DEFAULT false"
    )

    # ── Task ──────────────────────────────────────────
    op.execute(
        "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS enable_timing BOOLEAN NOT NULL DEFAULT false"
    )
    op.execute(
        "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS enable_timing_proofreading BOOLEAN NOT NULL DEFAULT false"
    )
    op.execute(
        "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS enable_publishing BOOLEAN NOT NULL DEFAULT false"
    )

    # ── StageFile ─────────────────────────────────────
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS stage_files (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            stage_id UUID NOT NULL REFERENCES task_stages(id) ON DELETE CASCADE,
            filename VARCHAR(500) NOT NULL,
            file_path VARCHAR(1000) NOT NULL,
            uploaded_by UUID NOT NULL REFERENCES users(id),
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS stage_files")

    op.execute("ALTER TABLE tasks DROP COLUMN IF EXISTS enable_timing")
    op.execute("ALTER TABLE tasks DROP COLUMN IF EXISTS enable_timing_proofreading")
    op.execute("ALTER TABLE tasks DROP COLUMN IF EXISTS enable_publishing")

    op.execute("ALTER TABLE users DROP COLUMN IF EXISTS is_timeliner")
    op.execute("ALTER TABLE users DROP COLUMN IF EXISTS is_timeline_proofreader")
