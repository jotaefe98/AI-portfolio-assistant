"""Use cases: list a person's past chats, reopen one with its messages, or delete one."""

from dataclasses import dataclass
from uuid import UUID

from portfolio.application.ports import ChatHistory, ChatSessionRepository
from portfolio.domain.chat import ChatSummary, MessageRecord, SessionNotFound, title_from
from portfolio.domain.tenancy import Asker


@dataclass(frozen=True, slots=True)
class OpenedChat:
    id: UUID
    title: str
    messages: tuple[MessageRecord, ...]


class ListChats:
    def __init__(self, sessions: ChatSessionRepository) -> None:
        self._sessions = sessions

    async def execute(self, asker: Asker) -> list[ChatSummary]:
        return await self._sessions.summaries(asker.scope, asker.user_id)


class OpenChat:
    def __init__(self, sessions: ChatSessionRepository, history: ChatHistory) -> None:
        self._sessions = sessions
        self._history = history

    async def execute(self, asker: Asker, session_id: UUID) -> OpenedChat:
        session = await self._sessions.get(asker.scope, session_id)
        # Someone else's chat in the same company looks the same as one that does not exist.
        if session is None or session.user_id != asker.user_id:
            raise SessionNotFound(str(session_id))
        messages = tuple(await self._history.all(asker.scope, session_id))
        first_question = next((m.content for m in messages if m.role == "user"), "")
        return OpenedChat(
            id=session_id,
            title=title_from(first_question) if first_question else "New chat",
            messages=messages,
        )


class DeleteChat:
    def __init__(self, sessions: ChatSessionRepository) -> None:
        self._sessions = sessions

    async def execute(self, asker: Asker, session_id: UUID) -> None:
        """Deletes one of the person's own chats. Someone else's looks like a missing one."""
        if not await self._sessions.delete(asker.scope, asker.user_id, session_id):
            raise SessionNotFound(str(session_id))
