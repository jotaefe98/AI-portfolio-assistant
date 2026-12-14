"""Ports: what the application needs from the outside world. Adapters implement them."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from portfolio.domain.analytics import ProductEvent
from portfolio.domain.chat import AnswerRecord, ChatSession, ChatSummary, MessageRecord
from portfolio.domain.documents import Document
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


class HealthProbe(Protocol):
    """Checks one dependency (a database, a model provider, ...)."""

    @property
    def name(self) -> str: ...

    async def is_healthy(self) -> bool:
        """Return False instead of raising when the dependency is down."""
        ...


class DocumentRepository(Protocol):
    """Reads documents. Every method takes the tenant scope; there is no unscoped read."""

    async def list_visible(self, scope: TenantScope) -> list[Document]:
        """Shared documents plus the tenant's own, never another tenant's."""
        ...

    async def get(self, scope: TenantScope, document_id: UUID) -> Document | None:
        """None if it does not exist or belongs to another tenant: the two look the same."""
        ...


class ChatSessionRepository(Protocol):
    """Chat sessions of one tenant. Every method takes the tenant scope."""

    async def start(self, scope: TenantScope, user_id: UUID) -> ChatSession:
        """Opens a session for a user of the scoped tenant; fails for any other user."""
        ...

    async def list_for_user(self, scope: TenantScope, user_id: UUID) -> list[ChatSession]:
        """The user's sessions, newest first. Empty for a user of another tenant."""
        ...

    async def get(self, scope: TenantScope, session_id: UUID) -> ChatSession | None:
        """None if it does not exist or belongs to another tenant: the two look the same."""
        ...

    async def summaries(self, scope: TenantScope, user_id: UUID) -> list[ChatSummary]:
        """The user's chats that have messages, most recently active first, each titled by
        its first question."""
        ...

    async def delete(self, scope: TenantScope, user_id: UUID, session_id: UUID) -> bool:
        """Marks the user's own session deleted. It is kept, with its messages, but no
        method here returns it again. False if there is no such session for that user in
        the scoped tenant (or it is already deleted); nothing changes then."""
        ...


class ChatProvider(Protocol):
    """A chat model behind some provider. Use cases never call it directly: the metered
    gateway is the only door to it (look for ModelGateway)."""

    @property
    def model(self) -> str: ...

    async def complete(self, request: ChatRequest) -> ChatCompletion: ...


class EmbeddingProvider(Protocol):
    """An embedding model behind some provider. Only the metered gateway calls it."""

    @property
    def model(self) -> str: ...

    async def embed(self, texts: tuple[str, ...], purpose: EmbeddingPurpose) -> Embeddings: ...


class UsageLog(Protocol):
    """Where every model call is recorded, with its tokens, latency and cost."""

    async def record(self, usage: ModelUsage) -> None: ...


class Clock(Protocol):
    """A monotonic clock in seconds, injectable so tests control time."""

    def __call__(self) -> float: ...


class DocumentWriter(Protocol):
    """Stores ingested documents and their chunks. Used by the admin CLI only: the API
    cannot write documents (look for Row-Level Security in the migrations).

    `owner` None means shared with every tenant; otherwise the document belongs to it.
    """

    async def stored_hash(self, owner: TenantScope | None, source: str) -> str | None:
        """The content hash stored for this source, or None if it was never ingested."""
        ...

    async def replace(
        self,
        owner: TenantScope | None,
        document: SourceDocument,
        chunks: Sequence[tuple[Chunk, Sequence[float]]],
    ) -> UUID:
        """Creates or updates the document and replaces all its chunks, atomically."""
        ...


class TenantDirectory(Protocol):
    """Creates and finds tenants. Admin CLI only: the API cannot write tenants."""

    async def create(self, name: str) -> TenantScope: ...

    async def find_by_name(self, name: str) -> TenantScope | None: ...

    async def list_names(self) -> list[str]: ...


class ChunkSearch(Protocol):
    """Searches the chunks a tenant may see: shared ones plus its own, never another's."""

    async def by_meaning(
        self, scope: TenantScope, embedding: Sequence[float], limit: int
    ) -> list[RetrievedChunk]:
        """Closest chunks to the query embedding (cosine distance), closest first."""
        ...

    async def by_keywords(self, scope: TenantScope, query: str, limit: int) -> list[RetrievedChunk]:
        """Full-text matches (English stemming), best first. Empty if no word matches."""
        ...


class ChatHistory(Protocol):
    """The messages of a chat session, inside one tenant."""

    async def recent(self, scope: TenantScope, session_id: UUID, limit: int) -> list[Turn]:
        """The last `limit` messages, oldest first."""
        ...

    async def append(
        self,
        scope: TenantScope,
        session_id: UUID,
        turn: Turn,
        answer: AnswerRecord | None = None,
    ) -> None:
        """Stores a message; an assistant message also keeps its answer's sources."""
        ...

    async def append_exchange(
        self, scope: TenantScope, session_id: UUID, question: str, answer: AnswerRecord, text: str
    ) -> None:
        """Stores a question and its answer together (one transaction, so one trip to the
        database instead of two, and never a question saved without its answer)."""
        ...

    async def all(self, scope: TenantScope, session_id: UUID) -> list[MessageRecord]:
        """Every message of the session, oldest first."""
        ...


class AudienceDirectory(Protocol):
    """Who is asking: the person's name and private context note."""

    async def get(self, scope: TenantScope, user_id: UUID) -> Audience | None:
        """None if the user does not exist in the scoped tenant."""
        ...


@dataclass(frozen=True, slots=True)
class Redeemed:
    """Who a login link signed in, and whether a new session was opened for it (False when
    the device was already signed in as that person)."""

    asker: Asker
    new_session: bool


class LoginSessions(Protocol):
    """Login links and sessions, by token hash. These run before the tenant is known."""

    async def redeem(
        self,
        link_hash: str,
        session_hash: str,
        session_expires_at: datetime,
        current_session_hash: str | None = None,
    ) -> Redeemed | None:
        """Opens a session with a valid login link (and counts the use), or, when the current
        session already belongs to the link's person, keeps that one. None for any invalid
        link."""
        ...

    async def resolve(self, session_hash: str) -> Asker | None:
        """The session's user, if the session is valid and the user still has access."""
        ...

    async def end(self, session_hash: str) -> None: ...


class AccessAdmin(Protocol):
    """Who may log in, managed by the admin CLI as the table owner."""

    async def add_user(
        self,
        scope: TenantScope,
        email: str,
        display_name: str,
        context_note: str,
        expires_at: datetime | None,
    ) -> UUID: ...

    async def find_user(self, email: str) -> UUID | None: ...

    async def set_user_note(self, user_id: UUID, note: str) -> None: ...

    async def archive_tenant(self, scope: TenantScope) -> None:
        """The tenant's users lose access at once; their data stays until deleted."""
        ...

    async def add_login_link(self, user_id: UUID, link_hash: str, expires_at: datetime) -> None: ...


class UsageCounter(Protocol):
    """Counts what has been used, for rate limits and spend caps."""

    async def usage(self, scope: TenantScope, user_id: UUID, windows: Windows) -> UsageSoFar:
        """Everything the limits need, read in one go (one round trip): the user's questions
        in the last minute and today, the user's and the tenant's spend today, and the
        global spend today and this month (every tenant and the admin CLI)."""
        ...


class Analytics(Protocol):
    """Product analytics. Fire and forget: returns at once and never raises, so analytics
    can never slow down or break a request."""

    def capture(self, event: ProductEvent) -> None: ...


class NoAnalytics:
    """Analytics switched off (no key configured, tests, the admin CLI)."""

    def capture(self, event: ProductEvent) -> None:
        pass
