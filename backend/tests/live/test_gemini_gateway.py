"""The whole gateway against the real provider. Costs tokens, so it is opt-in:
RUN_LIVE_MODEL_TESTS=1, with CHAT_MODEL, EMBEDDING_MODEL and the provider's key set.
Never part of CI."""

import os

import pytest

from portfolio.adapters.outbound.llm.litellm_providers import (
    LiteLLMChatProvider,
    LiteLLMEmbeddingProvider,
)
from portfolio.adapters.outbound.llm.prices import PRICE_TABLE
from portfolio.application.model_gateway import ModelGateway
from portfolio.domain.model_usage import (
    CallContext,
    ChatMessage,
    ChatRequest,
    EmbeddingPurpose,
)
from tests.fakes import FakeUsageLog

pytestmark = [
    pytest.mark.anyio,
    pytest.mark.live,
    pytest.mark.skipif(
        os.environ.get("RUN_LIVE_MODEL_TESTS") != "1", reason="RUN_LIVE_MODEL_TESTS is not 1"
    ),
]


@pytest.fixture
def usage_log() -> FakeUsageLog:
    return FakeUsageLog()


@pytest.fixture
def gateway(usage_log: FakeUsageLog) -> ModelGateway:
    return ModelGateway(
        chat=LiteLLMChatProvider(os.environ["CHAT_MODEL"]),
        embeddings=LiteLLMEmbeddingProvider(os.environ["EMBEDDING_MODEL"], dimensions=768),
        prices=PRICE_TABLE,
        usage_log=usage_log,
    )


async def test_a_real_chat_call_is_metered(gateway: ModelGateway, usage_log: FakeUsageLog) -> None:
    request = ChatRequest(messages=(ChatMessage("user", "Reply with the single word: ok"),))
    completion = await gateway.chat(CallContext(tenant_id=None), request)
    assert completion.text.strip()
    [row] = usage_log.rows
    assert row.succeeded and row.prompt_tokens > 0 and row.cost_usd > 0


async def test_a_real_embedding_call_is_metered(
    gateway: ModelGateway, usage_log: FakeUsageLog
) -> None:
    embeddings = await gateway.embed(
        CallContext(tenant_id=None), ("data pipelines",), EmbeddingPurpose.DOCUMENT
    )
    assert len(embeddings.vectors[0]) == 768
    assert usage_log.rows[0].succeeded
