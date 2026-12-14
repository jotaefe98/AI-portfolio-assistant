"""In-memory fakes of the ports, for unit tests."""

import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from portfolio.application.ports import Redeemed
from portfolio.domain.analytics import ProductEvent
from portfolio.domain.chat import AnswerRecord, ChatSession, ChatSummary, MessageRecord
from portfolio.domain.ingestion import Chunk, SourceDocument
from portfolio.domain.limits import UsageSoFar, Windows
from portfolio.domain.model_usage import (
    ChatCompletion,
    ChatRequest,
    EmbeddingPurpose,
    Embeddings,
    ModelUsage,
)
from portfolio.domain.prompting import Audience, Turn
from portfolio.domain.retrieval import RetrievedChunk
from portfolio.domain.tenancy import Asker, TenantScope


class FakeProbe:
    def __init__(self, name: str, healthy: bool = True, raises: bool = False) -> None:
        self.name = name
        self._healthy = healthy
        self._raises = raises

    async def is_healthy(self) -> bool:
        if self._raises:
            raise RuntimeError("boom")
        return self._healthy


class FakeChatProvider:
    """Answers with a fixed text and token counts, or raises."""

    def __init__(
        self,
        model: str = "fake-chat",
        text: str = "ok",
        prompt_tokens: int = 1_000,
        completion_tokens: int = 200,
        raises: Exception | None = None,
        delay_seconds: float = 0.0,
    ) -> None:
        self.model = model
        self._completion = ChatCompletion(text, prompt_tokens, completion_tokens)
        self._raises = raises
        self._delay = delay_seconds
        self.requests: list[ChatRequest] = []

    async def complete(self, request: ChatRequest) -> ChatCompletion:
        self.requests.append(request)
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._raises:
            raise self._raises
        return self._completion


class FakeEmbeddingProvider:
    """Returns one small deterministic vector per text."""

    def __init__(
        self, model: str = "fake-embedding", dimensions: int = 3, raises: Exception | None = None
    ) -> None:
        self.model = model
        self._dimensions = dimensions
        self._raises = raises
        self.purposes: list[EmbeddingPurpose] = []

    async def embed(self, texts: tuple[str, ...], purpose: EmbeddingPurpose) -> Embeddings:
        self.purposes.append(purpose)
        if self._raises:
            raise self._raises
        vectors = tuple(
            tuple(float(len(text) + i) for i in range(self._dimensions)) for text in texts
        )
        return Embeddings(vectors=vectors, prompt_tokens=sum(len(t.split()) for t in texts))


class FakeUsageLog:
    """Keeps recorded usage in memory, or fails every write."""

    def __init__(self, fails: bool = False) -> None:
        self.rows: list[ModelUsage] = []
        self._fails = fails

    async def record(self, usage: ModelUsage) -> None:
        if self._fails:
            raise RuntimeError("database down")
        self.rows.append(usage)


class FakeClock:
    """Each reading moves time forward by a fixed step."""

    def __init__(self, step_seconds: float = 0.25) -> None:
        self._now = 0.0
        self._step = step_seconds

    def __call__(self) -> float:
        current = self._now
        self._now += self._step
        return current


class FakeDocumentWriter:
    """Stores documents in memory, keyed by owner tenant and source."""

    def __init__(self) -> None:
        self.documents: dict[tuple[UUID | None, str], tuple[SourceDocument, list[Chunk]]] = {}

    async def stored_hash(self, owner: TenantScope | None, source: str) -> str | None:
        stored = self.documents.get((owner.tenant_id if owner else None, source))
        return stored[0].content_hash if stored else None

    async def replace(
        self,
        owner: TenantScope | None,
        document: SourceDocument,
        chunks: Sequence[tuple[Chunk, Sequence[float]]],
    ) -> UUID:
        key = (owner.tenant_id if owner else None, document.source)
        self.documents[key] = (document, [chunk for chunk, _ in chunks])
        return uuid4()


class FakeChunkSearch:
    """Returns fixed rankings, and remembers the scopes and limits it was asked for."""

    def __init__(self, by_meaning: list[RetrievedChunk], by_keywords: list[RetrievedChunk]) -> None:
        self._by_meaning = by_meaning
        self._by_keywords = by_keywords
        self.scopes: list[TenantScope] = []

    async def by_meaning(
        self, scope: TenantScope, embedding: Sequence[float], limit: int
    ) -> list[RetrievedChunk]:
        self.scopes.append(scope)
        return self._by_meaning[:limit]

    async def by_keywords(self, scope: TenantScope, query: str, limit: int) -> list[RetrievedChunk]:
        self.scopes.append(scope)
        return self._by_keywords[:limit]


class ScriptedChatProvider:
    """Replies with the given texts in order, one per call; records every request."""

    def __init__(self, *replies: str, model: str = "fake-chat") -> None:
        self.model = model
        self._replies = list(replies)
        self.requests: list[ChatRequest] = []

    async def complete(self, request: ChatRequest) -> ChatCompletion:
        self.requests.append(request)
        return ChatCompletion(self._replies.pop(0), prompt_tokens=100, completion_tokens=20)


class FakeAudienceDirectory:
    def __init__(self, audiences: dict[tuple[UUID, UUID], Audience]) -> None:
        self._audiences = audiences

    async def get(self, scope: TenantScope, user_id: UUID) -> Audience | None:
        return self._audiences.get((scope.tenant_id, user_id))


class FakeChatSessions:
    def __init__(self) -> None:
        self.sessions: dict[UUID, ChatSession] = {}
        # Deleted chats are kept, as in Postgres, but no method returns them.
        self.deleted: set[UUID] = set()

    def _live(self) -> list[ChatSession]:
        return [s for s in self.sessions.values() if s.id not in self.deleted]

    async def start(self, scope: TenantScope, user_id: UUID) -> ChatSession:
        session = ChatSession(uuid4(), scope.tenant_id, user_id, datetime.now(UTC))
        self.sessions[session.id] = session
        return session

    async def list_for_user(self, scope: TenantScope, user_id: UUID) -> list[ChatSession]:
        return [s for s in self._live() if (s.tenant_id, s.user_id) == (scope.tenant_id, user_id)]

    async def get(self, scope: TenantScope, session_id: UUID) -> ChatSession | None:
        session = self.sessions.get(session_id)
        if session is None or session.id in self.deleted:
            return None
        return session if session.tenant_id == scope.tenant_id else None

    async def delete(self, scope: TenantScope, user_id: UUID, session_id: UUID) -> bool:
        session = await self.get(scope, session_id)
        if session is None or session.user_id != user_id:
            return False
        self.deleted.add(session_id)
        return True

    async def summaries(self, scope: TenantScope, user_id: UUID) -> list[ChatSummary]:
        return [
            ChatSummary(s.id, "A chat", s.created_at)
            for s in self._live()
            if (s.tenant_id, s.user_id) == (scope.tenant_id, user_id)
        ]


class FakeChatHistory:
    def __init__(self) -> None:
        self.turns: dict[UUID, list[Turn]] = {}
        self.records: dict[UUID, list[MessageRecord]] = {}

    async def recent(self, scope: TenantScope, session_id: UUID, limit: int) -> list[Turn]:
        return self.turns.get(session_id, [])[-limit:]

    async def all(self, scope: TenantScope, session_id: UUID) -> list[MessageRecord]:
        return list(self.records.get(session_id, []))

    async def append(
        self,
        scope: TenantScope,
        session_id: UUID,
        turn: Turn,
        answer: AnswerRecord | None = None,
    ) -> None:
        self.turns.setdefault(session_id, []).append(turn)
        record = MessageRecord(turn.role, turn.content, datetime.now(UTC), answer)
        self.records.setdefault(session_id, []).append(record)

    async def append_exchange(
        self, scope: TenantScope, session_id: UUID, question: str, answer: AnswerRecord, text: str
    ) -> None:
        await self.append(scope, session_id, Turn("user", question))
        await self.append(scope, session_id, Turn("assistant", text), answer)


class FakeLoginSessions:
    """Login links and sessions by token hash, like the database functions."""

    def __init__(self) -> None:
        self.links: dict[str, Asker] = {}
        self.sessions: dict[str, Asker] = {}

    async def redeem(
        self,
        link_hash: str,
        session_hash: str,
        session_expires_at: datetime,
        current_session_hash: str | None = None,
    ) -> Redeemed | None:
        asker = self.links.get(link_hash)
        if asker is None:
            return None
        if current_session_hash and self.sessions.get(current_session_hash) == asker:
            return Redeemed(asker=asker, new_session=False)
        self.sessions[session_hash] = asker
        return Redeemed(asker=asker, new_session=True)

    async def resolve(self, session_hash: str) -> Asker | None:
        return self.sessions.get(session_hash)

    async def end(self, session_hash: str) -> None:
        self.sessions.pop(session_hash, None)


class FakeUsageCounter:
    """Returns fixed counts; records the windows it was asked about."""

    def __init__(
        self,
        questions: int = 0,
        user_spend: Decimal = Decimal(0),
        tenant_spend: Decimal = Decimal(0),
        global_spend: Decimal = Decimal(0),
    ) -> None:
        self.questions = questions
        self.user_spend = user_spend
        self.tenant_spend = tenant_spend
        self.global_spend = global_spend

    async def usage(self, scope: TenantScope, user_id: UUID, windows: Windows) -> UsageSoFar:
        return UsageSoFar(
            questions_last_minute=self.questions,
            questions_today=self.questions,
            user_spend_today=self.user_spend,
            tenant_spend_today=self.tenant_spend,
            global_spend_today=self.global_spend,
            global_spend_this_month=self.global_spend,
        )


class FakeAnalytics:
    """Keeps every event, to check what would be sent."""

    def __init__(self) -> None:
        self.events: list[ProductEvent] = []

    def capture(self, event: ProductEvent) -> None:
        self.events.append(event)

    def names(self) -> list[str]:
        return [event.name for event in self.events]
