"""PostgresChatSessionRepository against a real Postgres, connected as the API's role."""

from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.chat_session_repository import (
    PostgresChatSessionRepository,
)
from portfolio.application.ports import ChatSessionRepository
from portfolio.domain.tenancy import UserNotInTenant
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]


@pytest.fixture
def repository(app_engine: AsyncEngine) -> ChatSessionRepository:
    # Typed as the port: mypy checks that the adapter really implements it.
    return PostgresChatSessionRepository(app_engine)


async def test_starts_a_session_in_the_scoped_tenant(
    repository: ChatSessionRepository, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    session = await repository.start(a.scope, a.user_id)
    assert session.tenant_id == a.scope.tenant_id
    assert session.user_id == a.user_id


async def test_cannot_start_a_session_for_another_tenants_user(
    repository: ChatSessionRepository, two_tenants: TwoTenants
) -> None:
    with pytest.raises(UserNotInTenant):
        await repository.start(two_tenants.a.scope, two_tenants.b.user_id)
    with pytest.raises(UserNotInTenant):
        await repository.start(two_tenants.a.scope, uuid4())


async def test_lists_a_users_sessions_newest_first(
    repository: ChatSessionRepository, two_tenants: TwoTenants
) -> None:
    a = two_tenants.a
    first = await repository.start(a.scope, a.user_id)
    second = await repository.start(a.scope, a.user_id)
    listed = await repository.list_for_user(a.scope, a.user_id)
    assert [session.id for session in listed] == [second.id, first.id]


async def test_another_tenant_cannot_list_the_sessions(
    repository: ChatSessionRepository, two_tenants: TwoTenants
) -> None:
    a, b = two_tenants.a, two_tenants.b
    await repository.start(a.scope, a.user_id)
    assert await repository.list_for_user(b.scope, a.user_id) == []
    assert await repository.list_for_user(b.scope, b.user_id) == []
