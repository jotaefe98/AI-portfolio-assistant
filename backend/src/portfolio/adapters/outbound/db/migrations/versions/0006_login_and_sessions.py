"""Login links and login sessions, plus the few reads that must cross the tenant boundary.

Juan creates a one-time login link per person (admin CLI) and sends it himself. Opening it
starts a login session, kept in a cookie. Only SHA-256 hashes of link and session tokens
are stored, so a database leak does not let anyone log in.

Logging in happens before the tenant is known, so the API's role cannot do it through RLS.
Instead it may call a few narrow functions, owned by the table owner (SECURITY DEFINER), that
each return only the one answer they exist for. The API's role gets no policies at all on
the two new tables: it cannot read or write them directly.

Revision ID: 0006
Revises: 0005
"""

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE login_tokens (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id     uuid NOT NULL REFERENCES allowed_users (id) ON DELETE CASCADE,
            token_hash  text NOT NULL UNIQUE,
            expires_at  timestamptz NOT NULL,
            used_at     timestamptz,
            created_at  timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX login_tokens_user_id_idx ON login_tokens (user_id)")
    op.execute("""
        CREATE TABLE auth_sessions (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id     uuid NOT NULL REFERENCES allowed_users (id) ON DELETE CASCADE,
            token_hash  text NOT NULL UNIQUE,
            expires_at  timestamptz NOT NULL,
            ended_at    timestamptz,
            created_at  timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX auth_sessions_user_id_idx ON auth_sessions (user_id)")
    for table in ("login_tokens", "auth_sessions"):
        # RLS on and no policy: the API's role sees no rows and can write none.
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")

    # Shared by both functions below: may this user use the app right now?
    op.execute("""
        CREATE FUNCTION user_has_access(p_user_id uuid) RETURNS boolean
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
            SELECT EXISTS (
                SELECT 1 FROM allowed_users u JOIN tenants t ON t.id = u.tenant_id
                WHERE u.id = p_user_id
                  AND t.status = 'active'
                  AND (u.expires_at IS NULL OR u.expires_at > now())
            )
        $$
    """)

    # Spends a login token (once) and opens a login session in the same step.
    # Returns the user and tenant, or no row for any invalid token: unknown, used,
    # expired, or for a user who has no access. All look the same to the caller.
    op.execute("""
        CREATE FUNCTION redeem_login_token(
            p_token_hash text, p_session_hash text, p_session_expires_at timestamptz
        ) RETURNS TABLE (user_id uuid, tenant_id uuid)
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
        DECLARE
            v_user_id uuid;
        BEGIN
            UPDATE login_tokens lt SET used_at = now()
            WHERE lt.token_hash = p_token_hash AND lt.used_at IS NULL AND lt.expires_at > now()
            RETURNING lt.user_id INTO v_user_id;
            IF v_user_id IS NULL OR NOT user_has_access(v_user_id) THEN
                RETURN;
            END IF;
            INSERT INTO auth_sessions (user_id, token_hash, expires_at)
            VALUES (v_user_id, p_session_hash, p_session_expires_at);
            RETURN QUERY SELECT u.id, u.tenant_id FROM allowed_users u WHERE u.id = v_user_id;
        END
        $$
    """)

    # Who owns this login session, if it is still valid. Checked on every request, so
    # archiving a tenant or expiring a user takes effect immediately.
    op.execute("""
        CREATE FUNCTION resolve_auth_session(p_session_hash text)
        RETURNS TABLE (user_id uuid, tenant_id uuid)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
            SELECT u.id, u.tenant_id
            FROM auth_sessions s JOIN allowed_users u ON u.id = s.user_id
            WHERE s.token_hash = p_session_hash
              AND s.ended_at IS NULL AND s.expires_at > now()
              AND user_has_access(u.id)
        $$
    """)

    op.execute("""
        CREATE FUNCTION end_auth_session(p_session_hash text) RETURNS void
        LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
            UPDATE auth_sessions SET ended_at = now()
            WHERE token_hash = p_session_hash AND ended_at IS NULL
        $$
    """)

    # The global spend cap needs the total across all tenants; RLS would show only one.
    # This returns that single number and nothing else.
    op.execute("""
        CREATE FUNCTION global_spend_since(p_since timestamptz) RETURNS numeric
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
            SELECT COALESCE(SUM(cost_usd), 0) FROM llm_usage_logs WHERE created_at >= p_since
        $$
    """)

    # Only used inside the functions above (which run as the owner): nobody calls it directly.
    # The others stay callable by any role, as Postgres allows by default, so the migration
    # never names a role: each needs a secret token's hash to return anything, except the
    # global spend total, which is a single harmless number.
    op.execute("REVOKE EXECUTE ON FUNCTION user_has_access(uuid) FROM PUBLIC")


def downgrade() -> None:
    op.execute("DROP FUNCTION global_spend_since(timestamptz)")
    op.execute("DROP FUNCTION end_auth_session(text)")
    op.execute("DROP FUNCTION resolve_auth_session(text)")
    op.execute("DROP FUNCTION redeem_login_token(text, text, timestamptz)")
    op.execute("DROP FUNCTION user_has_access(uuid)")
    op.execute("DROP TABLE auth_sessions")
    op.execute("DROP TABLE login_tokens")
