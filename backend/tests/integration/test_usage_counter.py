"""Counting questions and spend for limits, as the API's role."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.chat_history import PostgresChatHistory
from portfolio.adapters.outbound.db.chat_session_repository import (
    PostgresChatSessionRepository,
)
from portfolio.adapters.outbound.db.tables import llm_usage_logs
from portfolio.adapters.outbound.db.usage_counter import PostgresUsageCounter
from portfolio.domain.prompting import Turn
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

HOUR_AGO = datetime.now(UTC) - timedelta(hours=1)


async def _spend(engine: AsyncEngine, tenant_id: object, user_id: object, usd: str) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            insert(llm_usage_logs).values(
                tenant_id=tenant_id,
                user_id=user_id,
                operation="chat",
                model="fake-chat",
                prompt_tokens=1,
                completion_tokens=1,
                latency_ms=1,
                cost_usd=Decimal(usd),
                price_version="test",
                status="ok",
            )
        )


async def test_counts_only_the_users_own_questions(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    session = await PostgresChatSessionRepository(app_engine).start(a.scope, a.user_id)
    history = PostgresChatHistory(app_engine)
    await history.append(a.scope, session.id, Turn("user", "one"))
    await history.append(a.scope, session.id, Turn("assistant", "answer"))
    await history.append(a.scope, session.id, Turn("user", "two"))

    counter = PostgresUsageCounter(app_engine)
    assert await counter.questions_since(a.scope, a.user_id, HOUR_AGO) == 2
    assert await counter.questions_since(a.scope, uuid4(), HOUR_AGO) == 0
    assert await counter.questions_since(two_tenants.b.scope, a.user_id, HOUR_AGO) == 0


async def test_spend_per_user_per_tenant_and_global(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a, b = two_tenants.a, two_tenants.b
    await _spend(owner_engine, a.scope.tenant_id, a.user_id, "0.10")
    await _spend(owner_engine, a.scope.tenant_id, None, "0.05")
    await _spend(owner_engine, b.scope.tenant_id, b.user_id, "0.20")
    await _spend(owner_engine, None, None, "0.01")  # admin CLI, no tenant

    counter = PostgresUsageCounter(app_engine)
    assert await counter.spend_since(a.scope, HOUR_AGO, a.user_id) == Decimal("0.10")
    assert await counter.spend_since(a.scope, HOUR_AGO) == Decimal("0.15")
    assert await counter.global_spend_since(HOUR_AGO) >= Decimal("0.36")
    assert await counter.spend_since(a.scope, datetime.now(UTC) + timedelta(hours=1)) == 0
