from decimal import Decimal
from types import MappingProxyType
from uuid import uuid4

import pytest

from portfolio.application.model_gateway import ModelGateway
from portfolio.domain.model_usage import (
    CallContext,
    ChatMessage,
    ChatRequest,
    EmbeddingPurpose,
    ModelCallFailed,
    ModelPrice,
    Operation,
    PriceTable,
    UnknownModelPrice,
)
from tests.fakes import (
    FakeAnalytics,
    FakeChatProvider,
    FakeClock,
    FakeEmbeddingProvider,
    FakeUsageLog,
)

pytestmark = pytest.mark.anyio

PRICES = PriceTable(
    version="test-1",
    prices=MappingProxyType(
        {
            "fake-chat": ModelPrice(Decimal("0.25"), Decimal("1.50")),
            "fake-embedding": ModelPrice(Decimal("0.15")),
        }
    ),
)
CONTEXT = CallContext(tenant_id=uuid4(), user_id=uuid4(), session_id=uuid4())
REQUEST = ChatRequest(messages=(ChatMessage("user", "Hello"),))


def _gateway(
    chat: FakeChatProvider | None = None,
    embeddings: FakeEmbeddingProvider | None = None,
    usage_log: FakeUsageLog | None = None,
    timeout_seconds: float = 20.0,
) -> ModelGateway:
    return ModelGateway(
        chat=chat or FakeChatProvider(),
        embeddings=embeddings or FakeEmbeddingProvider(),
        prices=PRICES,
        usage_log=usage_log if usage_log is not None else FakeUsageLog(),
        clock=FakeClock(step_seconds=0.25),
        timeout_seconds=timeout_seconds,
    )


def test_cost_is_tokens_times_price() -> None:
    price = ModelPrice(Decimal("0.25"), Decimal("1.50"))
    # 1,000 in at $0.25/M + 200 out at $1.50/M = 0.00025 + 0.0003
    assert price.cost(1_000, 200) == Decimal("0.00055000")


def test_cost_is_rounded_to_what_the_log_stores() -> None:
    assert ModelPrice(Decimal("0.15")).cost(1, 0) == Decimal("0.00000015")
    assert ModelPrice(Decimal("0.000001")).cost(1, 0) == Decimal("0E-8")


def test_a_model_without_a_price_is_refused_at_startup() -> None:
    with pytest.raises(UnknownModelPrice):
        _gateway(chat=FakeChatProvider(model="unpriced-model"))


async def test_a_chat_call_is_logged_with_tokens_latency_and_cost() -> None:
    usage_log = FakeUsageLog()
    completion = await _gateway(usage_log=usage_log).chat(CONTEXT, REQUEST)

    assert completion.text == "ok"
    [row] = usage_log.rows
    assert row.context == CONTEXT
    assert row.operation is Operation.CHAT
    assert row.model == "fake-chat"
    assert (row.prompt_tokens, row.completion_tokens) == (1_000, 200)
    assert row.latency_ms == 250
    assert row.cost_usd == Decimal("0.00055000")
    assert row.price_version == "test-1"
    assert row.succeeded and row.error is None


async def test_an_embedding_call_is_logged_with_its_cost() -> None:
    usage_log = FakeUsageLog()
    embeddings = FakeEmbeddingProvider()
    result = await _gateway(embeddings=embeddings, usage_log=usage_log).embed(
        CONTEXT, ("one two", "three"), EmbeddingPurpose.DOCUMENT
    )

    assert len(result.vectors) == 2
    assert embeddings.purposes == [EmbeddingPurpose.DOCUMENT]
    [row] = usage_log.rows
    assert row.operation is Operation.EMBEDDING
    assert (row.prompt_tokens, row.completion_tokens) == (3, 0)
    assert row.cost_usd == ModelPrice(Decimal("0.15")).cost(3, 0)


async def test_a_failed_call_is_logged_and_reported() -> None:
    usage_log = FakeUsageLog()
    chat = FakeChatProvider(raises=TimeoutError("slow"))
    with pytest.raises(ModelCallFailed):
        await _gateway(chat=chat, usage_log=usage_log).chat(CONTEXT, REQUEST)

    [row] = usage_log.rows
    assert not row.succeeded
    assert row.error == "TimeoutError"
    assert row.cost_usd == 0


async def test_a_call_that_takes_too_long_is_cut_off_logged_and_reported() -> None:
    usage_log = FakeUsageLog()
    chat = FakeChatProvider(delay_seconds=5)
    gateway = _gateway(chat=chat, usage_log=usage_log, timeout_seconds=0.05)
    with pytest.raises(ModelCallFailed):
        await gateway.chat(CONTEXT, REQUEST)

    [row] = usage_log.rows
    assert not row.succeeded
    assert row.error == "TimeoutError"


async def test_a_failing_usage_log_does_not_break_the_request(
    caplog: pytest.LogCaptureFixture,
) -> None:
    completion = await _gateway(usage_log=FakeUsageLog(fails=True)).chat(CONTEXT, REQUEST)
    assert completion.text == "ok"
    assert "usage_log_write_failed" in caplog.text


async def test_calls_for_shared_content_have_no_tenant() -> None:
    usage_log = FakeUsageLog()
    await _gateway(usage_log=usage_log).embed(
        CallContext(tenant_id=None), ("career",), EmbeddingPurpose.DOCUMENT
    )
    assert usage_log.rows[0].context.tenant_id is None


async def test_every_call_is_also_sent_to_analytics_with_its_cost_and_tenant() -> None:
    analytics = FakeAnalytics()
    gateway = ModelGateway(
        FakeChatProvider(), FakeEmbeddingProvider(), PRICES, FakeUsageLog(), analytics=analytics
    )
    await gateway.chat(CONTEXT, REQUEST)

    [event] = analytics.events
    assert event.name == "model called"
    assert (event.user_id, event.tenant_id) == (CONTEXT.user_id, CONTEXT.tenant_id)
    assert event.properties["cost_usd"] == 0.00055
    assert event.properties["operation"] == "chat"
    assert "Hello" not in repr(event.properties)  # metadata only, never the prompt
