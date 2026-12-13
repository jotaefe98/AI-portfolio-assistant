"""How many database round trips one question costs.

Locally the database answers in well under a millisecond, so a flow that makes many small
queries feels instant here and slow in the cloud, where each round trip costs a few
milliseconds in the same region and tens of milliseconds across regions. These tests run
a whole question against the real database (only the model is faked) and fail if a change
adds round trips beyond the budget, before that shows up as lag after a deploy. To feel
the lag by hand, run the stack in laggy mode (look for *Testing* in the README).
"""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.audience_directory import PostgresAudienceDirectory
from portfolio.adapters.outbound.db.chat_history import PostgresChatHistory
from portfolio.adapters.outbound.db.chat_session_repository import PostgresChatSessionRepository
from portfolio.adapters.outbound.db.chunk_search import PostgresChunkSearch
from portfolio.adapters.outbound.db.tables import EMBEDDING_DIMENSIONS
from portfolio.adapters.outbound.db.usage_counter import PostgresUsageCounter
from portfolio.adapters.outbound.db.usage_log import PostgresUsageLog
from portfolio.application.ask import AskQuestion
from portfolio.application.limits import CheckLimits
from portfolio.application.model_gateway import ModelGateway
from portfolio.application.retrieve import RetrieveChunks
from tests.fakes import FakeEmbeddingProvider, ScriptedChatProvider
from tests.integration.conftest import TwoTenants
from tests.unit.test_ask import LIMITS, PRICES

pytestmark = [pytest.mark.anyio, pytest.mark.integration]

# Round trips one question may cost: the first of a chat, and a follow-up in it. Each
# database step is its own transaction that first sets the tenant (BEGIN, set_config, the
# statement, COMMIT); all limits are read in one statement, and a question is saved with
# its answer. A follow-up also reads the chat and its history, and searches twice (short
# replies are searched alone and with the previous exchange, in parallel). Lower these as
# round trips are cut; raise them only on purpose, with the reason in the commit.
FIRST_QUESTION_BUDGET = 33
FOLLOW_UP_BUDGET = 45
# A cross-region round trip, to show what the budget means in time.
CROSS_REGION_MS = 40

NOT_IN_SOURCES = json.dumps(
    {
        "answered": False,
        "answer": "I do not have that information. Would you like to hear about his projects?",
        "citations": [],
        "confidence": "low",
    }
)


@contextmanager
def counted(engine: AsyncEngine) -> Iterator[list[str]]:
    """Every round trip to the database while the block runs: each statement, and the
    start and end of each transaction (BEGIN and COMMIT or ROLLBACK are trips too)."""
    statements: list[str] = []

    def record(_conn: Any, _cursor: Any, statement: str, *_args: Any) -> None:
        statements.append(statement)

    def marker(name: str) -> Any:
        return lambda *_args: statements.append(name)

    listeners = [
        ("before_cursor_execute", record),
        ("begin", marker("BEGIN")),
        ("commit", marker("COMMIT")),
        ("rollback", marker("ROLLBACK")),
    ]
    for name, listener in listeners:
        event.listen(engine.sync_engine, name, listener)
    try:
        yield statements
    finally:
        for name, listener in listeners:
            event.remove(engine.sync_engine, name, listener)


def _ask(engine: AsyncEngine) -> AskQuestion:
    gateway = ModelGateway(
        ScriptedChatProvider(NOT_IN_SOURCES, NOT_IN_SOURCES),
        FakeEmbeddingProvider(dimensions=EMBEDDING_DIMENSIONS),
        PRICES,
        PostgresUsageLog(engine),
    )
    return AskQuestion(
        "Sam Example",
        gateway,
        RetrieveChunks(gateway, PostgresChunkSearch(engine)),
        PostgresAudienceDirectory(engine),
        PostgresChatSessionRepository(engine),
        PostgresChatHistory(engine),
        CheckLimits(PostgresUsageCounter(engine), LIMITS),
    )


async def test_a_question_stays_within_its_round_trip_budget(
    app_engine: AsyncEngine, two_tenants: TwoTenants
) -> None:
    ask = _ask(app_engine)
    with counted(app_engine) as first:
        result = await ask.execute(two_tenants.a_asker, "What did he build?")
    with counted(app_engine) as follow_up:
        await ask.execute(two_tenants.a_asker, "Tell me more", session_id=result.session_id)

    import sys

    print("COUNTS", len(first), len(follow_up), file=sys.stderr)
    for label, statements, budget in (
        ("first question", first, FIRST_QUESTION_BUDGET),
        ("follow-up", follow_up, FOLLOW_UP_BUDGET),
    ):
        assert len(statements) <= budget, (
            f"A {label} made {len(statements)} database round trips (budget {budget}): "
            f"about {len(statements) * CROSS_REGION_MS} ms across regions."
        )
