"""Use case: answer one question with a grounded, cited answer, tailored to the asker."""

import logging
from dataclasses import dataclass
from types import MappingProxyType
from uuid import UUID

from portfolio.application.limits import CheckLimits
from portfolio.application.model_gateway import ModelGateway
from portfolio.application.ports import (
    Analytics,
    AudienceDirectory,
    ChatHistory,
    ChatSessionRepository,
    NoAnalytics,
)
from portfolio.application.retrieve import RetrieveChunks
from portfolio.domain.analytics import CHAT_STARTED, QUESTION_ASKED, ProductEvent
from portfolio.domain.answers import (
    ANSWER_SCHEMA,
    Answer,
    InvalidAnswer,
    cannot_answer,
    parse_answer,
)
from portfolio.domain.chat import AnswerRecord, SessionNotFound, cite
from portfolio.domain.model_usage import CallContext, ChatMessage, ChatRequest
from portfolio.domain.prompting import (
    build_messages,
    follow_up_context,
    repair_messages,
)
from portfolio.domain.retrieval import RetrievedChunk
from portfolio.domain.tenancy import Asker, UserNotInTenant

log = logging.getLogger(__name__)

MAX_QUESTION_CHARS = 1_000
# Earlier messages sent with each question: enough for follow-ups, bounded in cost.
HISTORY_TURNS = 20
FALLBACK = "I could not put together a reliable, sourced answer to that. Try rephrasing it."


@dataclass(frozen=True, slots=True)
class AskResult:
    session_id: UUID
    answer: Answer


class AskQuestion:
    def __init__(
        self,
        candidate: str,
        gateway: ModelGateway,
        retrieve: RetrieveChunks,
        audiences: AudienceDirectory,
        sessions: ChatSessionRepository,
        history: ChatHistory,
        limits: CheckLimits,
        analytics: Analytics | None = None,
    ) -> None:
        self._candidate = candidate
        self._gateway = gateway
        self._retrieve = retrieve
        self._audiences = audiences
        self._sessions = sessions
        self._history = history
        self._limits = limits
        self._analytics = analytics or NoAnalytics()

    async def execute(
        self, asker: Asker, question: str, session_id: UUID | None = None
    ) -> AskResult:
        question = question.strip()
        if not question or len(question) > MAX_QUESTION_CHARS:
            raise ValueError(f"the question must have 1 to {MAX_QUESTION_CHARS} characters")
        scope = asker.scope
        audience = await self._audiences.get(scope, asker.user_id)
        if audience is None:
            raise UserNotInTenant(str(asker.user_id))
        # Before anything that costs money: the question's embedding is its first model call.
        await self._limits.execute(asker)

        if session_id is None:
            session = await self._sessions.start(scope, asker.user_id)
        else:
            found = await self._sessions.get(scope, session_id)
            if found is None or found.user_id != asker.user_id:
                raise SessionNotFound(str(session_id))
            session = found

        context = CallContext(scope.tenant_id, user_id=asker.user_id, session_id=session.id)
        # A chat started just now has no history yet: no need to read it.
        history = (
            []
            if session_id is None
            else await self._history.recent(scope, session.id, HISTORY_TURNS)
        )
        retrieval = await self._retrieve.execute(
            scope, question, context, follow_up=follow_up_context(question, history)
        )
        sources = [ranked.chunk for ranked in retrieval.chunks]
        messages = build_messages(self._candidate, audience, sources, history, question)
        answer = await self._grounded_answer(context, messages, sources, audience.private_notes)

        await self._history.append_exchange(
            scope, session.id, question, _record_of(answer), answer.text
        )
        if session_id is None:
            self._analytics.capture(
                ProductEvent(CHAT_STARTED, asker.user_id, scope.tenant_id, _chat(session.id))
            )
        self._analytics.capture(
            ProductEvent(
                QUESTION_ASKED,
                asker.user_id,
                scope.tenant_id,
                MappingProxyType(
                    {
                        "chat_id": str(session.id),
                        "answered": answer.answered,
                        "confidence": str(answer.confidence),
                        "citations": len(answer.citations),
                        "sources_found": len(sources),
                        "follow_up": session_id is not None,
                    }
                ),
            )
        )
        return AskResult(session_id=session.id, answer=answer)

    async def _grounded_answer(
        self,
        context: CallContext,
        messages: tuple[ChatMessage, ...],
        sources: list[RetrievedChunk],
        private_notes: tuple[str, ...],
    ) -> Answer:
        """One try, one repair, then a safe fallback: never an ungrounded answer."""
        first = await self._gateway.chat(context, _request(messages))
        try:
            return parse_answer(first.text, sources, private_notes)
        except InvalidAnswer as problem:
            log.warning("answer_rejected", extra={"problem": str(problem), "attempt": 1})
            retry = repair_messages(messages, first.text, str(problem))
            second = await self._gateway.chat(context, _request(retry))
            try:
                return parse_answer(second.text, sources, private_notes)
            except InvalidAnswer as again:
                log.warning("answer_rejected", extra={"problem": str(again), "attempt": 2})
                return cannot_answer(FALLBACK)


def _chat(chat_id: UUID) -> MappingProxyType[str, str | None]:
    return MappingProxyType({"chat_id": str(chat_id)})


def _request(messages: tuple[ChatMessage, ...]) -> ChatRequest:
    return ChatRequest(messages=messages, response_schema=ANSWER_SCHEMA)


def _record_of(answer: Answer) -> AnswerRecord:
    return AnswerRecord(
        answered=answer.answered,
        confidence=answer.confidence,
        sources=tuple(cite(c.chunk, c.quote) for c in answer.citations),
    )
