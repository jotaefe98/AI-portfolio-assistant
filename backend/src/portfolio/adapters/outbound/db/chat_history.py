"""Outbound adapter: the messages of chat sessions, inside one tenant."""

from typing import Any
from uuid import UUID

from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import chat_messages
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.answers import Confidence
from portfolio.domain.chat import AnswerRecord, CitedSource, MessageRecord
from portfolio.domain.prompting import Turn
from portfolio.domain.tenancy import TenantScope


def _to_json(answer: AnswerRecord) -> dict[str, Any]:
    return {
        "answered": answer.answered,
        "confidence": answer.confidence.value,
        "sources": [
            {
                "chunk_id": str(s.chunk_id),
                "document_title": s.document_title,
                "source": s.source,
                "quote": s.quote,
                "kind": s.kind,
                "section": s.section,
                "context": s.context,
            }
            for s in answer.sources
        ],
    }


def _from_json(data: dict[str, Any] | None) -> AnswerRecord | None:
    if data is None:
        return None
    return AnswerRecord(
        answered=bool(data["answered"]),
        confidence=Confidence(data["confidence"]),
        sources=tuple(
            CitedSource(
                chunk_id=UUID(s["chunk_id"]),
                document_title=s["document_title"],
                source=s["source"],
                quote=s["quote"],
                # Answers saved before these were kept have none.
                kind=s.get("kind", ""),
                section=s.get("section", ""),
                context=s.get("context", ""),
            )
            for s in data["sources"]
        ),
    )


class PostgresChatHistory:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def recent(self, scope: TenantScope, session_id: UUID, limit: int) -> list[Turn]:
        query = (
            select(chat_messages.c.role, chat_messages.c.content)
            .where(chat_messages.c.tenant_id == scope.tenant_id)
            .where(chat_messages.c.session_id == session_id)
            .order_by(chat_messages.c.created_at.desc(), chat_messages.c.id.desc())
            .limit(limit)
        )
        async with tenant_transaction(self._engine, scope) as connection:
            rows = (await connection.execute(query)).all()
        return [Turn(role=row.role, content=row.content) for row in reversed(rows)]

    async def all(self, scope: TenantScope, session_id: UUID) -> list[MessageRecord]:
        query = (
            select(
                chat_messages.c.role,
                chat_messages.c.content,
                chat_messages.c.created_at,
                chat_messages.c.answer,
            )
            .where(chat_messages.c.tenant_id == scope.tenant_id)
            .where(chat_messages.c.session_id == session_id)
            .order_by(chat_messages.c.created_at, chat_messages.c.id)
        )
        async with tenant_transaction(self._engine, scope) as connection:
            rows = (await connection.execute(query)).all()
        return [
            MessageRecord(
                role=row.role,
                content=row.content,
                created_at=row.created_at,
                answer=_from_json(row.answer),
            )
            for row in rows
        ]

    async def append(
        self,
        scope: TenantScope,
        session_id: UUID,
        turn: Turn,
        answer: AnswerRecord | None = None,
    ) -> None:
        statement = insert(chat_messages).values(
            session_id=session_id,
            tenant_id=scope.tenant_id,
            role=turn.role,
            content=turn.content,
            answer=_to_json(answer) if answer else None,
        )
        async with tenant_transaction(self._engine, scope) as connection:
            await connection.execute(statement)

    async def append_exchange(
        self, scope: TenantScope, session_id: UUID, question: str, answer: AnswerRecord, text: str
    ) -> None:
        # Both rows in one transaction share its now(), so each takes the clock's own time
        # instead: the question then stays before its answer.
        rows = (("user", question, None), ("assistant", text, _to_json(answer)))
        async with tenant_transaction(self._engine, scope) as connection:
            for role, content, record in rows:
                await connection.execute(
                    insert(chat_messages).values(
                        session_id=session_id,
                        tenant_id=scope.tenant_id,
                        role=role,
                        content=content,
                        answer=record,
                        created_at=func.clock_timestamp(),
                    )
                )
