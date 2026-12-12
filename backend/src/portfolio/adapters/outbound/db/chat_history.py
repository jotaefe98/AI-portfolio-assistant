"""Outbound adapter: the messages of chat sessions, inside one tenant."""

from uuid import UUID

from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import chat_messages
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.prompting import Turn
from portfolio.domain.tenancy import TenantScope


class PostgresChatHistory:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def recent(self, scope: TenantScope, session_id: UUID, limit: int) -> list[Turn]:
        query = (
            select(chat_messages.c.role, chat_messages.c.content)
            .where(chat_messages.c.tenant_id == scope.tenant_id)
            .where(chat_messages.c.session_id == session_id)
            .order_by(chat_messages.c.created_at.desc(), chat_messages.c.id.desc())
            .limit(limit)
        )
        async with tenant_transaction(self._engine, scope) as connection:
            rows = (await connection.execute(query)).all()
        return [Turn(role=row.role, content=row.content) for row in reversed(rows)]

    async def append(self, scope: TenantScope, session_id: UUID, turn: Turn) -> None:
        statement = insert(chat_messages).values(
            session_id=session_id,
            tenant_id=scope.tenant_id,
            role=turn.role,
            content=turn.content,
        )
        async with tenant_transaction(self._engine, scope) as connection:
            await connection.execute(statement)
