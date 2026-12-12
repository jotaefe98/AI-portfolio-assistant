"""Outbound adapter: counts questions and spend for limits, as the API's role (RLS applies).

The global total is the one number that crosses tenants: it comes from a narrow database
function that returns only that sum.
"""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import chat_messages, chat_sessions, llm_usage_logs
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.tenancy import TenantScope


class PostgresUsageCounter:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def questions_since(self, scope: TenantScope, user_id: UUID, since: datetime) -> int:
        query = (
            select(func.count())
            .select_from(chat_messages)
            .join(
                chat_sessions,
                (chat_sessions.c.id == chat_messages.c.session_id)
                & (chat_sessions.c.tenant_id == chat_messages.c.tenant_id),
            )
            .where(chat_messages.c.tenant_id == scope.tenant_id)
            .where(chat_sessions.c.user_id == user_id)
            .where(chat_messages.c.role == "user")
            .where(chat_messages.c.created_at >= since)
        )
        async with tenant_transaction(self._engine, scope) as connection:
            count: int = (await connection.execute(query)).scalar_one()
        return count

    async def spend_since(
        self, scope: TenantScope, since: datetime, user_id: UUID | None = None
    ) -> Decimal:
        query = (
            select(func.coalesce(func.sum(llm_usage_logs.c.cost_usd), 0))
            .where(llm_usage_logs.c.tenant_id == scope.tenant_id)
            .where(llm_usage_logs.c.created_at >= since)
        )
        if user_id is not None:
            query = query.where(llm_usage_logs.c.user_id == user_id)
        async with tenant_transaction(self._engine, scope) as connection:
            total = (await connection.execute(query)).scalar_one()
        return Decimal(total)

    async def global_spend_since(self, since: datetime) -> Decimal:
        async with self._engine.connect() as connection:
            total = (
                await connection.execute(
                    text("SELECT global_spend_since(:since)"), {"since": since}
                )
            ).scalar_one()
        return Decimal(total)
