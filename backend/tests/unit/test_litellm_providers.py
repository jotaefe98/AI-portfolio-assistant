"""The LiteLLM adapters, with LiteLLM's own mock instead of a real provider: no network."""

from types import MappingProxyType

import pytest

from portfolio.adapters.outbound.llm.litellm_providers import (
    LiteLLMChatProvider,
    LiteLLMEmbeddingProvider,
)
from portfolio.application.ports import ChatProvider, EmbeddingProvider
from portfolio.domain.model_usage import ChatMessage, ChatRequest, EmbeddingPurpose

pytestmark = pytest.mark.anyio

REQUEST = ChatRequest(messages=(ChatMessage("user", "Hello"),))


async def test_chat_returns_the_text_and_token_counts() -> None:
    provider: ChatProvider = LiteLLMChatProvider(
        "gemini/gemini-3.1-flash-lite", call_options={"mock_response": "Hi there"}
    )
    completion = await provider.complete(REQUEST)
    assert completion.text == "Hi there"
    assert completion.prompt_tokens > 0 and completion.completion_tokens > 0


async def test_chat_accepts_a_response_schema() -> None:
    schema = MappingProxyType({"type": "object", "properties": {"a": {"type": "string"}}})
    provider = LiteLLMChatProvider(
        "gemini/gemini-3.1-flash-lite", call_options={"mock_response": '{"a": "b"}'}
    )
    request = ChatRequest(messages=REQUEST.messages, response_schema=schema)
    assert (await provider.complete(request)).text == '{"a": "b"}'


async def test_embeddings_return_one_vector_per_text() -> None:
    provider: EmbeddingProvider = LiteLLMEmbeddingProvider(
        "gemini/gemini-embedding-001", dimensions=4, call_options={"mock_response": [0.1] * 4}
    )
    embeddings = await provider.embed(("one",), EmbeddingPurpose.QUERY)
    assert embeddings.vectors == ((0.1, 0.1, 0.1, 0.1),)
    assert embeddings.prompt_tokens >= 0


async def test_embeddings_of_the_wrong_size_are_rejected() -> None:
    provider = LiteLLMEmbeddingProvider(
        "gemini/gemini-embedding-001", dimensions=768, call_options={"mock_response": [0.1] * 4}
    )
    with pytest.raises(ValueError, match="768"):
        await provider.embed(("one",), EmbeddingPurpose.DOCUMENT)
