"""Let a login link sign in any number of devices until it expires, so a person can open it
on a computer and later on a phone. Rate and spend limits still apply per person.

Each link now counts the devices it signed in (`uses`), so Juan can see how a link was used;
`used_at` becomes the last time it signed one in. Links issued before were one-time; the ones
already used stay used up.

Opening the link again on a device that is already signed in as the link's person opens no
new session: the function sees that device's current session and keeps it.

Revision ID: 0009
Revises: 0008
"""

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | None = None
depends_on: str | None = None

_ONE_TIME_REDEEM = """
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
"""


def upgrade() -> None:
    op.execute("ALTER TABLE login_tokens ADD COLUMN uses integer NOT NULL DEFAULT 0")
    op.execute("UPDATE login_tokens SET uses = 1 WHERE used_at IS NOT NULL")
    # One-time links already used were sent under the old rule: they stay used up.
    op.execute("UPDATE login_tokens SET expires_at = used_at WHERE used_at IS NOT NULL")

    op.execute("DROP FUNCTION redeem_login_token(text, text, timestamptz)")
    # Returns the user and tenant, and whether a new session was opened; no row for any
    # invalid link (unknown, expired, or for a user who has no access), all alike.
    op.execute("""
        CREATE FUNCTION redeem_login_token(
            p_token_hash text,
            p_session_hash text,
            p_session_expires_at timestamptz,
            p_current_session_hash text
        ) RETURNS TABLE (user_id uuid, tenant_id uuid, new_session boolean)
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
        DECLARE
            v_user_id uuid;
        BEGIN
            -- Already signed in on this device as the link's person: keep that session.
            SELECT lt.user_id INTO v_user_id
            FROM login_tokens lt JOIN auth_sessions s ON s.user_id = lt.user_id
            WHERE lt.token_hash = p_token_hash AND lt.expires_at > now()
              AND s.token_hash = p_current_session_hash
              AND s.ended_at IS NULL AND s.expires_at > now();
            IF v_user_id IS NOT NULL AND user_has_access(v_user_id) THEN
                RETURN QUERY
                    SELECT u.id, u.tenant_id, false FROM allowed_users u WHERE u.id = v_user_id;
                RETURN;
            END IF;

            -- Otherwise count the use and open a session for this device.
            UPDATE login_tokens lt SET uses = lt.uses + 1, used_at = now()
            WHERE lt.token_hash = p_token_hash AND lt.expires_at > now()
            RETURNING lt.user_id INTO v_user_id;
            IF v_user_id IS NULL OR NOT user_has_access(v_user_id) THEN
                RETURN;
            END IF;
            INSERT INTO auth_sessions (user_id, token_hash, expires_at)
            VALUES (v_user_id, p_session_hash, p_session_expires_at);
            RETURN QUERY
                SELECT u.id, u.tenant_id, true FROM allowed_users u WHERE u.id = v_user_id;
        END
        $$
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION redeem_login_token(text, text, timestamptz, text)")
    op.execute(_ONE_TIME_REDEEM)
    op.execute("ALTER TABLE login_tokens DROP COLUMN uses")
