from datetime import UTC, datetime
from uuid import uuid4

import pytest

from portfolio.application.chats import OpenChat
from portfolio.domain.chat import TITLE_CHARS, MessageRecord, SessionNotFound, title_from
from portfolio.domain.prompting import Turn
from tests.fakes import FakeChatHistory, FakeChatSessions
from tests.unit.test_ask import ASKER

pytestmark = pytest.mark.anyio


def test_a_short_question_is_its_own_title() -> None:
    assert title_from("  How fast\nis the API?  ") == "How fast is the API?"


def test_a_long_question_is_cut_at_a_word() -> None:
    title = title_from("word " * 40)
    assert len(title) <= TITLE_CHARS and title.endswith("word…")


async def test_opening_a_chat_returns_its_messages_titled_by_the_first_question() -> None:
    sessions, history = FakeChatSessions(), FakeChatHistory()
    session = await sessions.start(ASKER.scope, ASKER.user_id)
    await history.append(ASKER.scope, session.id, Turn("user", "First?"))
    await history.append(ASKER.scope, session.id, Turn("assistant", "Answer."))

    opened = await OpenChat(sessions, history).execute(ASKER, session.id)
    assert opened.title == "First?"
    assert [(m.role, m.content) for m in opened.messages] == [
        ("user", "First?"),
        ("assistant", "Answer."),
    ]
    assert all(isinstance(m, MessageRecord) for m in opened.messages)
    assert opened.messages[0].created_at <= datetime.now(UTC)


async def test_a_colleagues_chat_cannot_be_opened() -> None:
    sessions = FakeChatSessions()
    colleague = await sessions.start(ASKER.scope, uuid4())
    with pytest.raises(SessionNotFound):
        await OpenChat(sessions, FakeChatHistory()).execute(ASKER, colleague.id)
