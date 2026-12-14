"""Outbound adapter: counts questions and spend for limits, as the API's role (RLS applies).

Everything the limits need is read in one statement, in one transaction: checking six
limits with six queries cost six round trips, which a database in another region makes
slow. The global total is the one number that crosses tenants: it comes from a narrow
database function that returns only that sum.
"""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import ScalarSelect, func, select
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import chat_messages, chat_sessions, llm_usage_logs
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.limits import UsageSoFar, Windows
from portfolio.domain.tenancy import TenantScope


class PostgresUsageCounter:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def usage(self, scope: TenantScope, user_id: UUID, windows: Windows) -> UsageSoFar:
        def questions(since: datetime) -> ScalarSelect[int]:
            return (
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
                .scalar_subquery()
            )

        def spend(since: datetime, of_user: bool) -> ScalarSelect[Decimal]:
            query = (
                select(func.coalesce(func.sum(llm_usage_logs.c.cost_usd), 0))
                .where(llm_usage_logs.c.tenant_id == scope.tenant_id)
                .where(llm_usage_logs.c.created_at >= since)
            )
            if of_user:
                query = query.where(llm_usage_logs.c.user_id == user_id)
            return query.scalar_subquery()

        query = select(
            questions(windows.minute_ago).label("questions_last_minute"),
            questions(windows.start_of_day).label("questions_today"),
            spend(windows.start_of_day, of_user=True).label("user_spend_today"),
            spend(windows.start_of_day, of_user=False).label("tenant_spend_today"),
            func.global_spend_since(windows.start_of_day).label("global_spend_today"),
            func.global_spend_since(windows.start_of_month).label("global_spend_this_month"),
        )
        async with tenant_transaction(self._engine, scope) as connection:
            row = (await connection.execute(query)).one()
        return UsageSoFar(
            questions_last_minute=int(row.questions_last_minute),
            questions_today=int(row.questions_today),
            user_spend_today=Decimal(row.user_spend_today),
            tenant_spend_today=Decimal(row.tenant_spend_today),
            global_spend_today=Decimal(row.global_spend_today),
            global_spend_this_month=Decimal(row.global_spend_this_month),
        )
