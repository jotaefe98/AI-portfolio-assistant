"""Chat sessions, their messages, and the per-call model usage log: tenant-only data.

Revision ID: 0003
Revises: 0002
"""

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # Lets other tables reference "this user, in this tenant" as one key, so a row can't
    # point to a user of another tenant.
    op.execute("""
        ALTER TABLE allowed_users
            ADD CONSTRAINT allowed_users_id_tenant_key UNIQUE (id, tenant_id)
    """)

    op.execute("""
        CREATE TABLE chat_sessions (
            id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id  uuid NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
            user_id    uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            -- The user must belong to the same tenant as the session.
            FOREIGN KEY (user_id, tenant_id)
                REFERENCES allowed_users (id, tenant_id) ON DELETE CASCADE,
            UNIQUE (id, tenant_id)
        )
    """)
    op.execute("CREATE INDEX chat_sessions_user_id_idx ON chat_sessions (user_id, created_at)")

    op.execute("""
        CREATE TABLE chat_messages (
            id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            session_id uuid NOT NULL,
            tenant_id  uuid NOT NULL,
            role       text NOT NULL CHECK (role IN ('user', 'assistant')),
            content    text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            -- The message must belong to the same tenant as its session.
            FOREIGN KEY (session_id, tenant_id)
                REFERENCES chat_sessions (id, tenant_id) ON DELETE CASCADE
        )
    """)
    op.execute(
        "CREATE INDEX chat_messages_session_id_idx ON chat_messages (session_id, created_at)"
    )

    op.execute("""
        CREATE TABLE llm_usage_logs (
            id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            -- No foreign key on purpose: the cost history outlives a deleted tenant.
            -- NULL: a call made for no tenant (e.g. embedding shared documents).
            tenant_id         uuid,
            user_id           uuid REFERENCES allowed_users (id) ON DELETE SET NULL,
            session_id        uuid REFERENCES chat_sessions (id) ON DELETE SET NULL,
            operation         text NOT NULL CHECK (operation IN ('chat', 'embedding')),
            model             text NOT NULL,
            prompt_tokens     integer NOT NULL DEFAULT 0 CHECK (prompt_tokens >= 0),
            completion_tokens integer NOT NULL DEFAULT 0 CHECK (completion_tokens >= 0),
            latency_ms        integer NOT NULL CHECK (latency_ms >= 0),
            cost_usd          numeric(12, 8) NOT NULL CHECK (cost_usd >= 0),
            status            text NOT NULL CHECK (status IN ('ok', 'error')),
            error             text,
            created_at        timestamptz NOT NULL DEFAULT now()
        )
    """)
    # Spend limits sum cost per tenant, per user and overall over a time window.
    op.execute("CREATE INDEX llm_usage_logs_tenant_idx ON llm_usage_logs (tenant_id, created_at)")
    op.execute("CREATE INDEX llm_usage_logs_user_idx ON llm_usage_logs (user_id, created_at)")
    op.execute("CREATE INDEX llm_usage_logs_created_at_idx ON llm_usage_logs (created_at)")

    # Row-Level Security: the API's role reads and adds rows of its own tenant only.
    # Nothing is shared here, and nothing is updated or deleted by the API.
    for table in ("chat_sessions", "chat_messages", "llm_usage_logs"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"""
            CREATE POLICY tenant_reads_own ON {table}
                FOR SELECT USING (tenant_id = app_current_tenant())
        """)
        op.execute(f"""
            CREATE POLICY tenant_adds_own ON {table}
                FOR INSERT WITH CHECK (tenant_id = app_current_tenant())
        """)


def downgrade() -> None:
    op.execute("DROP TABLE llm_usage_logs")
    op.execute("DROP TABLE chat_messages")
    op.execute("DROP TABLE chat_sessions")
    op.execute("ALTER TABLE allowed_users DROP CONSTRAINT allowed_users_id_tenant_key")
