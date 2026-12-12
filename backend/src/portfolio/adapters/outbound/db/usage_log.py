"""Outbound adapter: the model usage log in Postgres."""

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import llm_usage_logs
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.model_usage import ModelUsage
from portfolio.domain.tenancy import TenantScope


class PostgresUsageLog:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def record(self, usage: ModelUsage) -> None:
        context = usage.context
        statement = insert(llm_usage_logs).values(
            tenant_id=context.tenant_id,
            user_id=context.user_id,
            session_id=context.session_id,
            operation=usage.operation.value,
            model=usage.model,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            latency_ms=usage.latency_ms,
            cost_usd=usage.cost_usd,
            price_version=usage.price_version,
            status="ok" if usage.succeeded else "error",
            error=usage.error,
        )
        if context.tenant_id is None:
            # Work for no tenant (e.g. embedding shared documents) is done by the admin
            # CLI as the table owner. The API's role cannot write such rows: RLS refuses.
            async with self._engine.begin() as connection:
                await connection.execute(statement)
            return
        async with tenant_transaction(self._engine, TenantScope(context.tenant_id)) as connection:
            await connection.execute(statement)
