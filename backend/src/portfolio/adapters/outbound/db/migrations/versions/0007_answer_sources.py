"""Keep each answer's sources, so a reopened chat still shows them.

An assistant message stores, next to its text, whether the sources held the answer, its
confidence, and the sources it cited: document title, source name and the exact quote. It
is a snapshot: re-ingesting a document later does not change what an old answer showed.
User messages leave it empty.

Revision ID: 0007
Revises: 0006
"""

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE chat_messages ADD COLUMN answer jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE chat_messages DROP COLUMN answer")
