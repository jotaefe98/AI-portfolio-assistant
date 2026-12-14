import json
from decimal import Decimal
from types import MappingProxyType
from uuid import uuid4

import pytest

from portfolio.application.ask import FALLBACK, AskQuestion
from portfolio.application.limits import CheckLimits
from portfolio.application.model_gateway import ModelGateway
from portfolio.application.ports import ChatProvider
from portfolio.application.retrieve import RetrieveChunks
from portfolio.domain.chat import SessionNotFound
from portfolio.domain.limits import Limit, LimitReached, Limits
from portfolio.domain.model_usage import ModelPrice, PriceTable
from portfolio.domain.prompting import Audience
from portfolio.domain.retrieval import RetrievedChunk
from portfolio.domain.tenancy import Asker, TenantScope, UserNotInTenant
from tests.fakes import (
    FakeAnalytics,
    FakeAudienceDirectory,
    FakeChatHistory,
    FakeChatSessions,
    FakeChunkSearch,
    FakeEmbeddingProvider,
    FakeUsageCounter,
    FakeUsageLog,
    ScriptedChatProvider,
)

pytestmark = pytest.mark.anyio

PRICES = PriceTable(
    version="test-1",
    prices=MappingProxyType(
        {"fake-chat": ModelPrice(Decimal(1)), "fake-embedding": ModelPrice(Decimal(1))}
    ),
)
ASKER = Asker(scope=TenantScope(uuid4()), user_id=uuid4())
NOTE = "Values reliability and cost visibility more than anything else in a hire."
AUDIENCE = Audience("Alex", NOTE)
CHUNK = RetrievedChunk(uuid4(), uuid4(), "Career", "career.md", "Sam cut p95 latency to 180 ms.")

GOOD = json.dumps(
    {
        "answered": True,
        "answer": "Sam cut p95 latency to 180 ms.",
        "citations": [{"source": 1, "quote": "p95 latency to 180 ms"}],
        "confidence": "high",
    }
)
BAD_QUOTE = GOOD.replace('p95 latency to 180 ms"}', 'latency of 90 ms"}')
LEAKING = json.dumps(
    {
        "answered": True,
        "answer": f"They told me: {NOTE}",
        "citations": [{"source": 1, "quote": "p95 latency"}],
        "confidence": "high",
    }
)


LIMITS = Limits(
    questions_per_minute=5,
    questions_per_day=50,
    user_daily_usd=Decimal("0.50"),
    tenant_daily_usd=Decimal(2),
    global_daily_usd=Decimal(5),
    global_monthly_usd=Decimal(30),
)


class Harness:
    def __init__(
        self,
        *replies: str,
        chat: ChatProvider | None = None,
        usage: FakeUsageCounter | None = None,
    ) -> None:
        self.chat = ScriptedChatProvider(*replies)
        self.usage_log = FakeUsageLog()
        self.sessions = FakeChatSessions()
        self.history = FakeChatHistory()
        self.analytics = FakeAnalytics()
        gateway = ModelGateway(
            chat or self.chat,
            FakeEmbeddingProvider(),
            PRICES,
            self.usage_log,
            analytics=self.analytics,
        )
        retrieve = RetrieveChunks(gateway, FakeChunkSearch([CHUNK], [CHUNK]))
        audiences = FakeAudienceDirectory({(ASKER.scope.tenant_id, ASKER.user_id): AUDIENCE})
        self.ask = AskQuestion(
            "Sam Example",
            gateway,
            retrieve,
            audiences,
            self.sessions,
            self.history,
            CheckLimits(usage or FakeUsageCounter(), LIMITS),
            analytics=self.analytics,
        )


async def test_a_valid_answer_is_returned_with_its_citations() -> None:
    harness = Harness(GOOD)
    result = await harness.ask.execute(ASKER, "How fast is the API?")
    assert result.answer.answered
    assert result.answer.citations[0].chunk == CHUNK
    assert len(harness.chat.requests) == 1


async def test_the_question_and_answer_are_saved_in_a_new_session() -> None:
    harness = Harness(GOOD)
    result = await harness.ask.execute(ASKER, "How fast is the API?")
    turns = harness.history.turns[result.session_id]
    assert [(t.role, t.content) for t in turns] == [
        ("user", "How fast is the API?"),
        ("assistant", "Sam cut p95 latency to 180 ms."),
    ]


async def test_a_follow_up_sends_the_earlier_conversation() -> None:
    harness = Harness(GOOD, GOOD)
    first = await harness.ask.execute(ASKER, "How fast is the API?")
    await harness.ask.execute(ASKER, "And before that?", session_id=first.session_id)
    roles = [m.role for m in harness.chat.requests[1].messages]
    assert roles == ["system", "user", "assistant", "user"]


async def test_an_invalid_answer_gets_one_repair() -> None:
    harness = Harness(BAD_QUOTE, GOOD)
    result = await harness.ask.execute(ASKER, "How fast is the API?")
    assert result.answer.answered
    repair = harness.chat.requests[1].messages
    assert repair[-2].content == BAD_QUOTE and "exact quote" in repair[-1].content


async def test_two_invalid_answers_fall_back_safely() -> None:
    harness = Harness(BAD_QUOTE, BAD_QUOTE)
    result = await harness.ask.execute(ASKER, "How fast is the API?")
    assert not result.answer.answered
    assert result.answer.text == FALLBACK and result.answer.citations == ()


async def test_an_answer_that_reveals_a_note_is_never_returned() -> None:
    harness = Harness(LEAKING, LEAKING)
    result = await harness.ask.execute(ASKER, "What do you know about me?")
    assert NOTE not in result.answer.text
    assert result.answer.text == FALLBACK


async def test_every_model_call_is_metered_for_the_asker_and_session() -> None:
    harness = Harness(BAD_QUOTE, GOOD)
    result = await harness.ask.execute(ASKER, "How fast is the API?")
    contexts = {row.context for row in harness.usage_log.rows}
    assert len(harness.usage_log.rows) == 3  # question embedding, answer, repair
    assert contexts == {
        type(row.context)(ASKER.scope.tenant_id, ASKER.user_id, result.session_id)
        for row in harness.usage_log.rows
    }


async def test_someone_elses_session_cannot_be_continued() -> None:
    harness = Harness(GOOD)
    other = await harness.sessions.start(ASKER.scope, uuid4())
    with pytest.raises(SessionNotFound):
        await harness.ask.execute(ASKER, "Hi", session_id=other.id)
    with pytest.raises(SessionNotFound):
        await harness.ask.execute(ASKER, "Hi", session_id=uuid4())


async def test_an_unknown_user_is_refused_before_any_model_call() -> None:
    harness = Harness(GOOD)
    with pytest.raises(UserNotInTenant):
        await harness.ask.execute(Asker(ASKER.scope, uuid4()), "Hi")
    assert harness.usage_log.rows == []


@pytest.mark.parametrize("question", ["", "   ", "x" * 1_001])
async def test_empty_or_overlong_questions_are_refused(question: str) -> None:
    with pytest.raises(ValueError, match="1 to 1000"):
        await Harness(GOOD).ask.execute(ASKER, question)


async def test_a_reached_limit_refuses_the_question_before_any_model_call() -> None:
    harness = Harness(GOOD, usage=FakeUsageCounter(global_spend=Decimal(5)))
    with pytest.raises(LimitReached) as reached:
        await harness.ask.execute(ASKER, "How fast is the API?")
    assert reached.value.limit is Limit.GLOBAL_DAILY_SPEND
    assert harness.usage_log.rows == [] and harness.chat.requests == []
    assert harness.history.turns == {}


async def test_a_first_question_sends_chat_started_question_asked_and_its_model_calls() -> None:
    harness = Harness(GOOD)
    result = await harness.ask.execute(ASKER, "How fast is the API?")

    names = harness.analytics.names()
    assert names.count("chat started") == 1
    assert names.count("question asked") == 1
    assert names.count("model called") == len(harness.usage_log.rows)
    asked = next(e for e in harness.analytics.events if e.name == "question asked")
    assert (asked.user_id, asked.tenant_id) == (ASKER.user_id, ASKER.scope.tenant_id)
    assert asked.properties["chat_id"] == str(result.session_id)
    assert asked.properties["answered"] is True


async def test_events_never_carry_the_question_or_the_answer() -> None:
    harness = Harness(GOOD)
    result = await harness.ask.execute(ASKER, "How fast is the API?")

    sent = repr([e.properties for e in harness.analytics.events])
    assert "How fast is the API?" not in sent
    assert result.answer.text not in sent


async def test_a_follow_up_does_not_start_a_new_chat() -> None:
    harness = Harness(GOOD, GOOD)
    first = await harness.ask.execute(ASKER, "How fast is the API?")
    await harness.ask.execute(ASKER, "And the database?", session_id=first.session_id)

    assert harness.analytics.names().count("chat started") == 1
    last = [e for e in harness.analytics.events if e.name == "question asked"][-1]
    assert last.properties["follow_up"] is True
