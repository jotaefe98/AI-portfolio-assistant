"""Outbound adapter: chat sessions in Postgres, always inside one tenant."""

from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine

from portfolio.adapters.outbound.db.tables import chat_messages, chat_sessions
from portfolio.adapters.outbound.db.tenant_transaction import tenant_transaction
from portfolio.domain.chat import ChatSession, ChatSummary, title_from
from portfolio.domain.tenancy import TenantScope, UserNotInTenant

_COLUMNS = (
    chat_sessions.c.id,
    chat_sessions.c.tenant_id,
    chat_sessions.c.user_id,
    chat_sessions.c.created_at,
)


# A deleted chat is kept but treated as gone: never listed, opened or continued.
_NOT_DELETED = chat_sessions.c.deleted_at.is_(None)


class PostgresChatSessionRepository:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def start(self, scope: TenantScope, user_id: UUID) -> ChatSession:
        # The tenant always comes from the scope, never from the caller.
        statement = (
            insert(chat_sessions)
            .values(tenant_id=scope.tenant_id, user_id=user_id)
            .returning(*_COLUMNS)
        )
        try:
            async with tenant_transaction(self._engine, scope) as connection:
                row = (await connection.execute(statement)).one()
        except IntegrityError as error:
            # The composite foreign key (user, tenant) refused it: not a user of this tenant.
            raise UserNotInTenant(str(user_id)) from error
        return ChatSession(**row._asdict())

    async def list_for_user(self, scope: TenantScope, user_id: UUID) -> list[ChatSession]:
        query = (
            select(*_COLUMNS)
            .where(chat_sessions.c.tenant_id == scope.tenant_id)
            .where(chat_sessions.c.user_id == user_id)
            .where(_NOT_DELETED)
            .order_by(chat_sessions.c.created_at.desc(), chat_sessions.c.id)
        )
        async with tenant_transaction(self._engine, scope) as connection:
            rows = (await connection.execute(query)).all()
        return [ChatSession(**row._asdict()) for row in rows]

    async def get(self, scope: TenantScope, session_id: UUID) -> ChatSession | None:
        query = (
            select(*_COLUMNS)
            .where(chat_sessions.c.tenant_id == scope.tenant_id)
            .where(chat_sessions.c.id == session_id)
            .where(_NOT_DELETED)
        )
        async with tenant_transaction(self._engine, scope) as connection:
            row = (await connection.execute(query)).one_or_none()
        return ChatSession(**row._asdict()) if row else None

    async def delete(self, scope: TenantScope, user_id: UUID, session_id: UUID) -> bool:
        statement = (
            update(chat_sessions)
            .where(chat_sessions.c.tenant_id == scope.tenant_id)
            .where(chat_sessions.c.user_id == user_id)
            .where(chat_sessions.c.id == session_id)
            .where(_NOT_DELETED)
            .values(deleted_at=func.now())
            .returning(chat_sessions.c.id)
        )
        async with tenant_transaction(self._engine, scope) as connection:
            deleted = (await connection.execute(statement)).one_or_none()
        return deleted is not None

    async def summaries(self, scope: TenantScope, user_id: UUID) -> list[ChatSummary]:
        messages = chat_messages.c
        # The first question of each session (its title) and its latest activity.
        first_question = (
            select(messages.content)
            .where(messages.session_id == chat_sessions.c.id)
            .where(messages.tenant_id == chat_sessions.c.tenant_id)
            .where(messages.role == "user")
            .order_by(messages.created_at, messages.id)
            .limit(1)
            .scalar_subquery()
        )
        last_activity = (
            select(func.max(messages.created_at))
            .where(messages.session_id == chat_sessions.c.id)
            .where(messages.tenant_id == chat_sessions.c.tenant_id)
            .scalar_subquery()
        )
        inner = (
            select(
                chat_sessions.c.id,
                first_question.label("first_question"),
                last_activity.label("updated_at"),
            )
            .where(chat_sessions.c.tenant_id == scope.tenant_id)
            .where(chat_sessions.c.user_id == user_id)
            .where(_NOT_DELETED)
            .subquery()
        )
        query = (
            select(inner)
            .where(inner.c.first_question.is_not(None))
            .order_by(inner.c.updated_at.desc())
        )
        async with tenant_transaction(self._engine, scope) as connection:
            rows = (await connection.execute(query)).all()
        return [
            ChatSummary(id=row.id, title=title_from(row.first_question), updated_at=row.updated_at)
            for row in rows
        ]
