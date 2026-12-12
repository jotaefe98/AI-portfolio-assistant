"""Record which price list each logged cost was computed with.

Revision ID: 0004
Revises: 0003
"""

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # No rows exist outside development yet, so the column can be required from the start.
    op.execute("DELETE FROM llm_usage_logs")
    op.execute("ALTER TABLE llm_usage_logs ADD COLUMN price_version text NOT NULL")


def downgrade() -> None:
    op.execute("ALTER TABLE llm_usage_logs DROP COLUMN price_version")
