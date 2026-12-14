from decimal import Decimal
from types import MappingProxyType
from uuid import uuid4

import pytest

from portfolio.application.model_gateway import ModelGateway
from portfolio.application.retrieve import RetrieveChunks
from portfolio.domain.model_usage import CallContext, EmbeddingPurpose, ModelPrice, PriceTable
from portfolio.domain.retrieval import RRF_K, RetrievedChunk, reciprocal_rank_fusion
from portfolio.domain.tenancy import TenantScope
from tests.fakes import FakeChatProvider, FakeChunkSearch, FakeEmbeddingProvider, FakeUsageLog

pytestmark = pytest.mark.anyio

PRICES = PriceTable(
    version="test-1",
    prices=MappingProxyType(
        {"fake-chat": ModelPrice(Decimal(1)), "fake-embedding": ModelPrice(Decimal(1))}
    ),
)
SCOPE = TenantScope(tenant_id=uuid4())


def _chunk(name: str) -> RetrievedChunk:
    return RetrievedChunk(
        id=uuid4(), document_id=uuid4(), document_title=name, source=f"{name}.md", content=name
    )


A, B, C, D = (_chunk(name) for name in "ABCD")


def test_a_chunk_found_by_both_searches_ranks_first() -> None:
    fused = reciprocal_rank_fusion([[A, B, C], [C, D]])
    assert fused[0].chunk == C
    assert fused[0].score == pytest.approx(1 / (RRF_K + 3) + 1 / (RRF_K + 1))


def test_fusion_keeps_every_chunk_once_in_score_order() -> None:
    fused = reciprocal_rank_fusion([[A, B], [B, A, D]])
    assert {item.chunk for item in fused} == {A, B, D}
    scores = [item.score for item in fused]
    assert scores == sorted(scores, reverse=True)


def test_ties_keep_first_seen_order() -> None:
    fused = reciprocal_rank_fusion([[A], [B]])
    assert [item.chunk for item in fused] == [A, B]


def test_empty_rankings_fuse_to_nothing() -> None:
    assert reciprocal_rank_fusion([[], []]) == []


def _retrieve(search: FakeChunkSearch, usage_log: FakeUsageLog) -> RetrieveChunks:
    embeddings = FakeEmbeddingProvider()
    gateway = ModelGateway(FakeChatProvider(), embeddings, PRICES, usage_log)
    return RetrieveChunks(gateway, search)


async def test_retrieval_fuses_both_searches_and_keeps_the_top_n() -> None:
    search = FakeChunkSearch(by_meaning=[A, B, C], by_keywords=[C, D])
    usage_log = FakeUsageLog()
    result = await _retrieve(search, usage_log).execute(
        SCOPE, "question", CallContext(SCOPE.tenant_id), top_n=2
    )
    assert [item.chunk for item in result.chunks] == [C, A]
    assert result.by_meaning == (A, B, C) and result.by_keywords == (C, D)
    assert search.scopes == [SCOPE, SCOPE]


class _TopicSearch(FakeChunkSearch):
    """Finds A for the bare question and B for the text with the previous exchange."""

    async def by_keywords(self, scope: TenantScope, query: str, limit: int) -> list[RetrievedChunk]:
        self.scopes.append(scope)
        return [B] if "previous" in query else [A]


async def test_a_follow_up_is_searched_alone_and_with_context_in_one_embedding_call() -> None:
    search = _TopicSearch(by_meaning=[], by_keywords=[])
    usage_log = FakeUsageLog()
    result = await _retrieve(search, usage_log).execute(
        SCOPE, "stack of velada", CallContext(SCOPE.tenant_id), follow_up="previous\nstack"
    )
    assert {item.chunk for item in result.chunks} == {A, B}
    assert result.chunks[0].chunk == A  # the question's own match first
    assert len(search.scopes) == 4 and len(usage_log.rows) == 1


async def test_the_question_embedding_is_metered_for_the_asker() -> None:
    usage_log = FakeUsageLog()
    user_id = uuid4()
    await _retrieve(FakeChunkSearch([A], [A]), usage_log).execute(
        SCOPE, "question", CallContext(SCOPE.tenant_id, user_id=user_id)
    )
    [row] = usage_log.rows
    assert row.context.user_id == user_id


async def test_the_cost_context_must_match_the_scope() -> None:
    with pytest.raises(ValueError, match="scoped tenant"):
        await _retrieve(FakeChunkSearch([], []), FakeUsageLog()).execute(
            SCOPE, "question", CallContext(tenant_id=uuid4())
        )


def test_queries_are_embedded_as_queries() -> None:
    assert EmbeddingPurpose.QUERY.value == "query"


def test_an_eval_case_hits_only_with_the_right_source_and_phrase() -> None:
    from portfolio.domain.evaluation import EvalCase

    right = RetrievedChunk(uuid4(), uuid4(), "T", "career.md", "Worked with XLIFF files.")
    wrong_source = RetrievedChunk(uuid4(), uuid4(), "T", "other.md", "XLIFF too.")
    case = EvalCase(question="q", source="career.md", contains="xliff")
    assert case.is_hit([wrong_source, right])
    assert not case.is_hit([wrong_source])
    assert not case.is_hit([A, B, C, D, wrong_source, right], at=5)


def test_the_report_counts_hits_at_each_depth() -> None:
    from portfolio.domain.evaluation import CaseResult, EvalCase, EvalReport

    case = EvalCase(question="q", source="s", contains="c")
    report = EvalReport(
        results=(
            CaseResult(case, hybrid=1, meaning_only=2, keywords_only=None),
            CaseResult(case, hybrid=4, meaning_only=1, keywords_only=7),
        )
    )
    assert report.hit_rate("hybrid", at=1) == 0.5
    assert report.hit_rate("hybrid", at=5) == 1.0
    assert report.hit_rate("keywords_only", at=5) == 0.0
