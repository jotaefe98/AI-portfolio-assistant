"""PostgresUsageLog against a real Postgres."""

from collections.abc import AsyncIterator
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import llm_usage_logs
from portfolio.adapters.outbound.db.usage_log import PostgresUsageLog
from portfolio.application.ports import UsageLog
from portfolio.domain.model_usage import CallContext, ModelUsage, Operation
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

TEST_MODEL = "usage-log-test-model"


def _usage(context: CallContext, succeeded: bool = True) -> ModelUsage:
    return ModelUsage(
        context=context,
        operation=Operation.CHAT,
        model=TEST_MODEL,
        prompt_tokens=1_000,
        completion_tokens=200,
        latency_ms=850,
        cost_usd=Decimal("0.00055"),
        price_version="test-1",
        succeeded=succeeded,
        error=None if succeeded else "TimeoutError",
    )


@pytest.fixture
async def owner_rows(owner_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    """Reads rows as the owner, and removes this test's rows afterwards."""
    yield owner_engine
    async with owner_engine.begin() as connection:
        await connection.execute(delete(llm_usage_logs).where(llm_usage_logs.c.model == TEST_MODEL))


async def _rows_for(engine: AsyncEngine, tenant_id: UUID | None) -> list[dict[str, object]]:
    query = select(llm_usage_logs).where(llm_usage_logs.c.model == TEST_MODEL)
    query = query.where(
        llm_usage_logs.c.tenant_id.is_(None)
        if tenant_id is None
        else llm_usage_logs.c.tenant_id == tenant_id
    )
    async with engine.connect() as connection:
        return [dict(row._mapping) for row in (await connection.execute(query)).all()]


async def test_records_a_tenant_call_as_the_apis_role(
    app_engine: AsyncEngine, owner_rows: AsyncEngine, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    usage_log: UsageLog = PostgresUsageLog(app_engine)
    await usage_log.record(_usage(CallContext(a.scope.tenant_id, user_id=a.user_id)))

    [row] = await _rows_for(owner_rows, a.scope.tenant_id)
    assert row["user_id"] == a.user_id
    assert (row["prompt_tokens"], row["completion_tokens"]) == (1_000, 200)
    assert row["latency_ms"] == 850
    assert row["cost_usd"] == Decimal("0.00055")
    assert row["price_version"] == "test-1"
    assert row["status"] == "ok"


async def test_records_failed_calls(
    app_engine: AsyncEngine, owner_rows: AsyncEngine, two_tenants: TwoTenants
) -> None:
    tenant_id = two_tenants.a.scope.tenant_id
    await PostgresUsageLog(app_engine).record(_usage(CallContext(tenant_id), succeeded=False))
    [row] = await _rows_for(owner_rows, tenant_id)
    assert (row["status"], row["error"]) == ("error", "TimeoutError")


async def test_the_apis_role_cannot_record_calls_for_no_tenant(
    app_engine: AsyncEngine, owner_rows: AsyncEngine
) -> None:
    with pytest.raises(DBAPIError, match="row-level security"):
        await PostgresUsageLog(app_engine).record(_usage(CallContext(tenant_id=None)))


async def test_the_owner_records_calls_for_no_tenant(owner_rows: AsyncEngine) -> None:
    await PostgresUsageLog(owner_rows).record(_usage(CallContext(tenant_id=None)))
    assert len(await _rows_for(owner_rows, None)) == 1
