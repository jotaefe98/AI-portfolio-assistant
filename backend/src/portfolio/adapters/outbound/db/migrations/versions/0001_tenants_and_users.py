"""Tenants (companies) and the people allowed to use the assistant, isolated by tenant.

Revision ID: 0001
Revises:
"""

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # The tenant the current request acts for. The API sets it per transaction with
    # set_config('app.tenant_id', ..., true). Not set means NULL: no tenant is visible.
    op.execute("""
        CREATE FUNCTION app_current_tenant() RETURNS uuid
        LANGUAGE sql STABLE
        AS $$ SELECT NULLIF(current_setting('app.tenant_id', true), '')::uuid $$
    """)

    op.execute("""
        CREATE TABLE tenants (
            id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            name         text NOT NULL UNIQUE,
            -- Written by Juan; steers answers, never shown to users.
            context_note text NOT NULL DEFAULT '' CHECK (length(context_note) <= 1000),
            status       text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived')),
            created_at   timestamptz NOT NULL DEFAULT now()
        )
    """)

    op.execute("""
        CREATE TABLE allowed_users (
            id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id    uuid NOT NULL REFERENCES tenants (id) ON DELETE CASCADE,
            email        text NOT NULL,
            display_name text NOT NULL,
            -- Written by Juan; steers answers, never shown to users.
            context_note text NOT NULL DEFAULT '' CHECK (length(context_note) <= 1000),
            expires_at   timestamptz,
            created_at   timestamptz NOT NULL DEFAULT now()
        )
    """)
    # One account per email, whatever the capitalisation.
    op.execute("CREATE UNIQUE INDEX allowed_users_email_key ON allowed_users (lower(email))")
    op.execute("CREATE INDEX allowed_users_tenant_id_idx ON allowed_users (tenant_id)")

    # Row-Level Security. The API's role only reads these tables, and only its own
    # tenant's rows. With no policy for INSERT, UPDATE or DELETE, those are refused;
    # tenants and users are managed by the admin CLI, which connects as the table owner.
    op.execute("ALTER TABLE tenants ENABLE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY tenant_reads_itself ON tenants
            FOR SELECT USING (id = app_current_tenant())
    """)
    op.execute("ALTER TABLE allowed_users ENABLE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY tenant_reads_its_users ON allowed_users
            FOR SELECT USING (tenant_id = app_current_tenant())
    """)


def downgrade() -> None:
    op.execute("DROP TABLE allowed_users")
    op.execute("DROP TABLE tenants")
    op.execute("DROP FUNCTION app_current_tenant()")
