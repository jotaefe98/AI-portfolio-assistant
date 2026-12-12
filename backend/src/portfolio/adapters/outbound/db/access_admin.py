"""Outbound adapter: users, notes, archiving and login links, for the admin CLI (owner)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import allowed_users, login_tokens, tenants
from portfolio.domain.tenancy import TenantScope


class PostgresAccessAdmin:
    def __init__(self, owner_engine: AsyncEngine) -> None:
        self._engine = owner_engine

    async def add_user(
        self,
        scope: TenantScope,
        email: str,
        display_name: str,
        context_note: str,
        expires_at: datetime | None,
    ) -> UUID:
        statement = (
            insert(allowed_users)
            .values(
                tenant_id=scope.tenant_id,
                email=email.strip(),
                display_name=display_name,
                context_note=context_note,
                expires_at=expires_at,
            )
            .returning(allowed_users.c.id)
        )
        async with self._engine.begin() as connection:
            user_id: UUID = (await connection.execute(statement)).scalar_one()
        return user_id

    async def find_user(self, email: str) -> UUID | None:
        # Emails are unique regardless of case (see the migrations).
        query = select(allowed_users.c.id).where(
            func.lower(allowed_users.c.email) == email.strip().lower()
        )
        async with self._engine.connect() as connection:
            user_id: UUID | None = (await connection.execute(query)).scalar_one_or_none()
        return user_id

    async def set_tenant_note(self, scope: TenantScope, note: str) -> None:
        statement = update(tenants).where(tenants.c.id == scope.tenant_id).values(context_note=note)
        async with self._engine.begin() as connection:
            await connection.execute(statement)

    async def set_user_note(self, user_id: UUID, note: str) -> None:
        statement = (
            update(allowed_users).where(allowed_users.c.id == user_id).values(context_note=note)
        )
        async with self._engine.begin() as connection:
            await connection.execute(statement)

    async def archive_tenant(self, scope: TenantScope) -> None:
        statement = update(tenants).where(tenants.c.id == scope.tenant_id).values(status="archived")
        async with self._engine.begin() as connection:
            await connection.execute(statement)

    async def add_login_link(self, user_id: UUID, link_hash: str, expires_at: datetime) -> None:
        statement = insert(login_tokens).values(
            user_id=user_id, token_hash=link_hash, expires_at=expires_at
        )
        async with self._engine.begin() as connection:
            await connection.execute(statement)
