"""Remember what each document's content was when it was ingested.

Re-ingesting an unchanged document is then skipped, so it is not embedded (and paid for)
again.

Revision ID: 0005
Revises: 0004
"""

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # Rows ingested before this column existed get an empty hash: re-ingesting them updates it.
    op.execute("ALTER TABLE documents ADD COLUMN content_hash text NOT NULL DEFAULT ''")
    op.execute("ALTER TABLE documents ALTER COLUMN content_hash DROP DEFAULT")


def downgrade() -> None:
    op.execute("ALTER TABLE documents DROP COLUMN content_hash")
