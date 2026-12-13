"""Let people delete their own chats, as a flag: the rows stay.

A deleted chat gets a `deleted_at` time. The API then treats it as gone: it is not listed,
opened or continued. Its messages and usage logs stay, so costs and spend limits still
count what it used.

The API's role may now update chat sessions of its own tenant, but a trigger allows one
update only: setting `deleted_at`, once. It cannot move a chat to another person or
company, or bring a deleted one back.

Revision ID: 0008
Revises: 0007
"""

from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE chat_sessions ADD COLUMN deleted_at timestamptz")
    op.execute("""
        CREATE FUNCTION chat_sessions_only_mark_deleted() RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF NEW.id <> OLD.id
                OR NEW.tenant_id <> OLD.tenant_id
                OR NEW.user_id <> OLD.user_id
                OR NEW.created_at <> OLD.created_at
                OR OLD.deleted_at IS NOT NULL
                OR NEW.deleted_at IS NULL
            THEN
                RAISE EXCEPTION 'a chat session can only be marked deleted, once';
            END IF;
            RETURN NEW;
        END
        $$
    """)
    op.execute("""
        CREATE TRIGGER chat_sessions_only_mark_deleted
            BEFORE UPDATE ON chat_sessions
            FOR EACH ROW EXECUTE FUNCTION chat_sessions_only_mark_deleted()
    """)
    op.execute("""
        CREATE POLICY tenant_updates_own ON chat_sessions
            FOR UPDATE USING (tenant_id = app_current_tenant())
            WITH CHECK (tenant_id = app_current_tenant())
    """)


def downgrade() -> None:
    op.execute("DROP POLICY tenant_updates_own ON chat_sessions")
    op.execute("DROP TRIGGER chat_sessions_only_mark_deleted ON chat_sessions")
    op.execute("DROP FUNCTION chat_sessions_only_mark_deleted()")
    op.execute("ALTER TABLE chat_sessions DROP COLUMN deleted_at")
