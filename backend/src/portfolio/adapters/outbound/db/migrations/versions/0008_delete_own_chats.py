"""Let people delete their own chats.

The API's role may now delete chat sessions of its own tenant. Their messages go with them
(ON DELETE CASCADE). Usage logs stay, with the session link cleared (ON DELETE SET NULL),
so spend limits and costs still count what the deleted chat used.

Revision ID: 0008
Revises: 0007
"""

from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("""
        CREATE POLICY tenant_deletes_own ON chat_sessions
            FOR DELETE USING (tenant_id = app_current_tenant())
    """)


def downgrade() -> None:
    op.execute("DROP POLICY tenant_deletes_own ON chat_sessions")
