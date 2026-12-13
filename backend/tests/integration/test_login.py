"""Login links and sessions against a real Postgres: links are issued as the owner (admin
CLI), and redeemed and checked as the API's role, through the narrow functions only."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.access_admin import PostgresAccessAdmin
from portfolio.adapters.outbound.db.login_sessions import PostgresLoginSessions
from portfolio.adapters.outbound.db.tables import allowed_users, auth_sessions, login_tokens
from portfolio.application.access import Authenticate, IssueLoginLink, LogIn, LogOut
from portfolio.domain.access import InvalidLogin, hash_token
from tests.integration.conftest import TwoTenants

pytestmark = [pytest.mark.anyio, pytest.mark.integration]


def _clock(at: datetime) -> Callable[[], datetime]:
    return lambda: at


async def _link_for(owner_engine: AsyncEngine, email: str, now: datetime | None = None) -> str:
    issue = IssueLoginLink(PostgresAccessAdmin(owner_engine), _clock(now or datetime.now(UTC)))
    return (await issue.execute(email)).token


async def _email(owner_engine: AsyncEngine, tenants: TwoTenants) -> str:
    async with owner_engine.connect() as connection:
        query = select(allowed_users.c.email).where(allowed_users.c.id == tenants.a.user_id)
        email: str = (await connection.execute(query)).scalar_one()
    return email


async def test_a_login_link_opens_a_session_for_its_user_and_tenant(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    link = await _link_for(owner_engine, await _email(owner_engine, two_tenants))
    sessions = PostgresLoginSessions(app_engine)

    logged_in = await LogIn(sessions).execute(link)
    assert logged_in.asker == two_tenants.a_asker
    assert await Authenticate(sessions).execute(logged_in.session_token) == two_tenants.a_asker


async def _uses(owner_engine: AsyncEngine, link: str) -> int:
    async with owner_engine.connect() as connection:
        query = select(login_tokens.c.uses).where(login_tokens.c.token_hash == hash_token(link))
        uses: int = (await connection.execute(query)).scalar_one()
    return uses


async def test_a_link_signs_in_any_number_of_devices_and_counts_them(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    link = await _link_for(owner_engine, await _email(owner_engine, two_tenants))
    sessions = PostgresLoginSessions(app_engine)
    devices = [await LogIn(sessions).execute(link) for _ in range(4)]
    tokens = {device.session_token for device in devices}
    assert None not in tokens and len(tokens) == 4
    for device in devices:
        assert await Authenticate(sessions).execute(device.session_token) == two_tenants.a_asker
    assert await _uses(owner_engine, link) == 4


async def test_opening_the_link_again_on_a_signed_in_device_keeps_its_session(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    link = await _link_for(owner_engine, await _email(owner_engine, two_tenants))
    log_in = LogIn(PostgresLoginSessions(app_engine))
    first = await log_in.execute(link)
    again = await log_in.execute(link, first.session_token)
    assert again.session_token is None and again.asker == two_tenants.a_asker
    assert await _uses(owner_engine, link) == 1


async def test_another_persons_session_does_not_count_as_signed_in(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    async with owner_engine.connect() as connection:
        query = select(allowed_users.c.email).where(allowed_users.c.id == two_tenants.b.user_id)
        b_email: str = (await connection.execute(query)).scalar_one()
    log_in = LogIn(PostgresLoginSessions(app_engine))
    b_device = await log_in.execute(await _link_for(owner_engine, b_email))
    a_link = await _link_for(owner_engine, await _email(owner_engine, two_tenants))
    switched = await log_in.execute(a_link, b_device.session_token)
    assert switched.session_token is not None and switched.asker == two_tenants.a_asker


async def test_unknown_and_expired_links_fail_the_same_way(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    week_ago = datetime.now(UTC) - timedelta(days=8)
    expired = await _link_for(owner_engine, await _email(owner_engine, two_tenants), week_ago)
    log_in = LogIn(PostgresLoginSessions(app_engine))
    for link in ("made-up-token", expired):
        with pytest.raises(InvalidLogin):
            await log_in.execute(link)


async def test_archiving_the_tenant_ends_access_at_once(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    sessions = PostgresLoginSessions(app_engine)
    admin = PostgresAccessAdmin(owner_engine)
    email = await _email(owner_engine, two_tenants)
    logged_in = await LogIn(sessions).execute(await _link_for(owner_engine, email))
    unused_link = await _link_for(owner_engine, email)

    await admin.archive_tenant(two_tenants.a.scope)

    assert await Authenticate(sessions).execute(logged_in.session_token) is None
    with pytest.raises(InvalidLogin):
        await LogIn(sessions).execute(unused_link)


async def test_an_expired_user_loses_access(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    sessions = PostgresLoginSessions(app_engine)
    logged_in = await LogIn(sessions).execute(
        await _link_for(owner_engine, await _email(owner_engine, two_tenants))
    )
    async with owner_engine.begin() as connection:
        await connection.execute(
            update(allowed_users)
            .where(allowed_users.c.id == two_tenants.a.user_id)
            .values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
        )
    assert await Authenticate(sessions).execute(logged_in.session_token) is None


async def test_logging_out_ends_the_session(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    sessions = PostgresLoginSessions(app_engine)
    logged_in = await LogIn(sessions).execute(
        await _link_for(owner_engine, await _email(owner_engine, two_tenants))
    )
    assert logged_in.session_token is not None
    await LogOut(sessions).execute(logged_in.session_token)
    assert await Authenticate(sessions).execute(logged_in.session_token) is None


async def test_only_hashes_are_stored(
    owner_engine: AsyncEngine, app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    link = await _link_for(owner_engine, await _email(owner_engine, two_tenants))
    logged_in = await LogIn(PostgresLoginSessions(app_engine)).execute(link)
    async with owner_engine.connect() as connection:
        stored = set((await connection.execute(select(login_tokens.c.token_hash))).scalars())
        stored |= set((await connection.execute(select(auth_sessions.c.token_hash))).scalars())
    assert link not in stored and logged_in.session_token not in stored


async def test_the_apis_role_cannot_read_the_token_tables(app_engine: AsyncEngine) -> None:
    async with app_engine.connect() as connection:
        for table in ("login_tokens", "auth_sessions"):
            count = (await connection.execute(text(f"SELECT count(*) FROM {table}"))).scalar()
            assert count == 0, f"{table} must look empty to the API's role"
        with pytest.raises(DBAPIError):
            await connection.execute(text("SELECT user_has_access(gen_random_uuid())"))
