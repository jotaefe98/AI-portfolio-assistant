"""Chat sessions and their messages: always owned by one tenant, never shared."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from portfolio.domain.answers import Confidence

# Chats are titled by their first question, cut to this length. No model call is needed.
TITLE_CHARS = 80


class SessionNotFound(Exception):
    """The session does not exist, or belongs to someone else: the two look the same."""


@dataclass(frozen=True, slots=True)
class ChatSession:
    id: UUID
    tenant_id: UUID
    user_id: UUID
    created_at: datetime


@dataclass(frozen=True, slots=True)
class CitedSource:
    """A source as an answer showed it. A snapshot: later re-ingestion does not change it."""

    chunk_id: UUID
    document_title: str
    source: str
    quote: str


@dataclass(frozen=True, slots=True)
class AnswerRecord:
    """What is kept of an answer besides its text."""

    answered: bool
    confidence: Confidence
    sources: tuple[CitedSource, ...]


@dataclass(frozen=True, slots=True)
class MessageRecord:
    role: str  # "user" or "assistant"
    content: str
    created_at: datetime
    answer: AnswerRecord | None = None  # assistant messages only


@dataclass(frozen=True, slots=True)
class ChatSummary:
    id: UUID
    title: str
    updated_at: datetime


def title_from(first_question: str) -> str:
    """A chat's title: its first question on one line, cut at a word if it is long."""
    title = " ".join(first_question.split())
    if len(title) <= TITLE_CHARS:
        return title
    cut = title[: TITLE_CHARS - 1].rsplit(" ", 1)[0]
    return f"{cut}…"
