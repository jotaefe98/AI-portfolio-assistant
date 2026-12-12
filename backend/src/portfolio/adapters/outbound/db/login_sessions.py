"""Outbound adapter: login links and sessions, through the narrow database functions.

These calls happen before the tenant is known, so they cannot go through RLS. The API's role
has no access to the token tables; it can only call the functions defined in the migrations.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Row, text
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.domain.tenancy import Asker, TenantScope


def _asker(row: Row[tuple[UUID, UUID]] | None) -> Asker | None:
    if row is None:
        return None
    return Asker(scope=TenantScope(row.tenant_id), user_id=row.user_id)


class PostgresLoginSessions:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def redeem(
        self, link_hash: str, session_hash: str, session_expires_at: datetime
    ) -> Asker | None:
        statement = text(
            "SELECT user_id, tenant_id FROM redeem_login_token(:link, :session, :expires)"
        )
        async with self._engine.begin() as connection:
            row = (
                await connection.execute(
                    statement,
                    {"link": link_hash, "session": session_hash, "expires": session_expires_at},
                )
            ).one_or_none()
        return _asker(row)

    async def resolve(self, session_hash: str) -> Asker | None:
        statement = text("SELECT user_id, tenant_id FROM resolve_auth_session(:session)")
        async with self._engine.connect() as connection:
            row = (await connection.execute(statement, {"session": session_hash})).one_or_none()
        return _asker(row)

    async def end(self, session_hash: str) -> None:
        async with self._engine.begin() as connection:
            await connection.execute(
                text("SELECT end_auth_session(:session)"), {"session": session_hash}
            )
