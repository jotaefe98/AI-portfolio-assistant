"""The API endpoints, with fake adapters behind the real use cases."""

import asyncio
import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from portfolio.adapters.inbound.http.app import SESSION_COOKIE, Access, build_http_app
from portfolio.application.access import Authenticate, DevLogIn, IssueLoginLink, LogIn, LogOut
from portfolio.application.chats import DeleteChat, ListChats, OpenChat
from portfolio.application.health import CheckReadiness
from portfolio.application.limits import ShowUsage
from portfolio.domain.access import hash_token
from portfolio.domain.tenancy import Asker
from tests.fakes import (
    FakeAudienceDirectory,
    FakeChatProvider,
    FakeLoginSessions,
    FakeUsageCounter,
)
from tests.unit.test_ask import ASKER, AUDIENCE, CHUNK, GOOD, LIMITS, Harness


async def _noop() -> None:
    return None


LINK = "a-login-link-token"


def _client(harness: Harness | None, logged_in: bool = True) -> TestClient:
    """A client for the app; with a harness, the ask endpoint and login are served and the
    client has used its login link (unless logged_in is False)."""
    sessions = FakeLoginSessions()
    sessions.links[hash_token(LINK)] = ASKER
    access = Access(
        log_in=LogIn(sessions),
        authenticate=Authenticate(sessions),
        log_out=LogOut(sessions),
        audiences=FakeAudienceDirectory({(ASKER.scope.tenant_id, ASKER.user_id): AUDIENCE}),
        candidate="Sam Rivera",
        contact_url="https://example.test/sam",
        secure_cookie=False,  # the test client talks plain HTTP
    )
    app = build_http_app(
        check_readiness=CheckReadiness([]),
        cors_allowed_origins=[],
        on_shutdown=_noop,
        access=access if harness else None,
        ask=harness.ask if harness else None,
        list_chats=ListChats(harness.sessions) if harness else None,
        open_chat=OpenChat(harness.sessions, harness.history) if harness else None,
        delete_chat=DeleteChat(harness.sessions) if harness else None,
        show_usage=ShowUsage(FakeUsageCounter(questions=2), LIMITS) if harness else None,
    )
    client = TestClient(app)
    if harness and logged_in:
        assert client.post("/api/login", json={"token": LINK}).status_code == 200
    return client


def test_without_a_login_method_the_endpoint_does_not_exist() -> None:
    response = _client(None).post("/api/ask", json={"question": "Hi"})
    assert response.status_code == 404


def test_an_anonymous_request_is_refused() -> None:
    response = _client(Harness(GOOD), logged_in=False).post("/api/ask", json={"question": "Hi"})
    assert response.status_code == 401


def test_returns_a_cited_answer_and_its_session() -> None:
    response = _client(Harness(GOOD)).post("/api/ask", json={"question": "How fast is it?"})
    assert response.status_code == 200
    body = response.json()
    assert body["answered"] is True
    assert body["citations"] == [
        {
            "chunk_id": str(CHUNK.id),
            "document_title": "Career",
            "source": "career.md",
            "quote": "p95 latency to 180 ms",
            # The chunk has no section prefix and no kind, so only its text comes back.
            "kind": "",
            "section": "",
            "context": "Sam cut p95 latency to 180 ms.",
        }
    ]
    assert body["session_id"]


def test_the_tenant_comes_from_the_login_not_the_body() -> None:
    harness = Harness(GOOD)
    response = _client(harness).post(
        "/api/ask", json={"question": "Hi", "tenant_id": str(uuid4()), "user_id": str(uuid4())}
    )
    assert response.status_code == 200
    assert {row.context.tenant_id for row in harness.usage_log.rows} == {ASKER.scope.tenant_id}


@pytest.mark.parametrize("question", ["", "x" * 1_001])
def test_invalid_questions_are_rejected_before_any_model_call(question: str) -> None:
    harness = Harness(GOOD)
    response = _client(harness).post("/api/ask", json={"question": question})
    assert response.status_code == 422
    assert harness.usage_log.rows == []


def test_an_unknown_conversation_is_not_found() -> None:
    response = _client(Harness(GOOD)).post(
        "/api/ask", json={"question": "Hi", "session_id": str(uuid4())}
    )
    assert response.status_code == 404


def test_a_model_outage_is_a_clear_503() -> None:
    harness = Harness(chat=FakeChatProvider(raises=TimeoutError("slow")))
    response = _client(harness).post("/api/ask", json={"question": "Hi"})
    assert response.status_code == 503
    assert "temporarily unavailable" in response.json()["detail"]


def test_good_answer_fixture_is_valid_json() -> None:
    assert json.loads(GOOD)["answered"] is True


def test_a_login_link_sets_an_http_only_session_cookie() -> None:
    client = _client(Harness(GOOD), logged_in=False)
    response = client.post("/api/login", json={"token": LINK})
    assert response.status_code == 200
    assert response.json() == {"name": "Alex", "candidate": "Sam Rivera"}
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_opening_the_link_again_on_a_signed_in_device_keeps_its_session() -> None:
    client = _client(Harness(GOOD), logged_in=False)
    assert client.post("/api/login", json={"token": LINK}).status_code == 200
    again = client.post("/api/login", json={"token": LINK})
    assert again.status_code == 200 and "set-cookie" not in again.headers
    assert client.get("/api/me").status_code == 200
    assert client.post("/api/login", json={"token": "made-up"}).status_code == 401


def test_the_login_page_learns_whose_portfolio_it_is_without_signing_in() -> None:
    body = _client(Harness(GOOD), logged_in=False).get("/api/welcome").json()
    assert body == {"candidate": "Sam Rivera", "contact_url": "https://example.test/sam"}


def test_me_shows_the_name_but_never_the_note() -> None:
    body = _client(Harness(GOOD)).get("/api/me").json()
    assert body == {"name": "Alex", "candidate": "Sam Rivera"}
    assert AUDIENCE.person_note not in str(body)


def test_logging_out_ends_the_session() -> None:
    client = _client(Harness(GOOD))
    assert client.post("/api/logout").status_code == 204
    assert client.get("/api/me").status_code == 401
    assert client.post("/api/ask", json={"question": "Hi"}).status_code == 401


def test_a_made_up_cookie_is_refused() -> None:
    client = _client(Harness(GOOD), logged_in=False)
    client.cookies.set("portfolio_session", "guess")
    assert client.get("/api/me").status_code == 401


def test_a_reached_limit_is_a_429_with_a_clear_message() -> None:
    harness = Harness(GOOD, usage=FakeUsageCounter(questions=5))
    response = _client(harness).post("/api/ask", json={"question": "Hi"})
    assert response.status_code == 429
    assert "Wait a minute" in response.json()["detail"]
    assert harness.usage_log.rows == []


def test_a_chat_can_be_listed_and_reopened_with_its_sources() -> None:
    client = _client(Harness(GOOD))
    asked = client.post("/api/ask", json={"question": "How fast is it?"}).json()

    listed = client.get("/api/chats").json()
    assert [c["id"] for c in listed] == [asked["session_id"]]

    opened = client.get(f"/api/chats/{asked['session_id']}").json()
    question, answer = opened["messages"]
    assert question == {
        "role": "user",
        "text": "How fast is it?",
        "answered": None,
        "confidence": None,
        "citations": [],
    }
    assert answer["answered"] is True and answer["confidence"] == "high"
    assert answer["citations"] == asked["citations"]
    assert opened["title"] == "How fast is it?"


def test_someone_elses_or_an_unknown_chat_is_not_found() -> None:
    harness = Harness(GOOD)
    other = asyncio.run(harness.sessions.start(ASKER.scope, uuid4()))
    client = _client(harness)
    assert client.get(f"/api/chats/{other.id}").status_code == 404
    assert client.get(f"/api/chats/{uuid4()}").status_code == 404


def test_a_chat_can_be_deleted_once_and_only_by_its_owner() -> None:
    harness = Harness(GOOD)
    mine = asyncio.run(harness.sessions.start(ASKER.scope, ASKER.user_id))
    colleagues = asyncio.run(harness.sessions.start(ASKER.scope, uuid4()))
    client = _client(harness)
    assert client.delete(f"/api/chats/{colleagues.id}").status_code == 404
    assert colleagues.id not in harness.sessions.deleted
    assert client.delete(f"/api/chats/{mine.id}").status_code == 204
    # Kept, but gone for the person: not listed, opened, continued or deleted again.
    assert mine.id in harness.sessions.sessions
    assert client.get("/api/chats").json() == []
    assert client.get(f"/api/chats/{mine.id}").status_code == 404
    asked = client.post("/api/ask", json={"question": "More?", "session_id": str(mine.id)})
    assert asked.status_code == 404
    assert client.delete(f"/api/chats/{mine.id}").status_code == 404


def test_chats_need_a_login() -> None:
    assert _client(Harness(GOOD), logged_in=False).get("/api/chats").status_code == 401


class _OneUserAdmin:
    """Issues login links for one known person, like the admin adapter."""

    def __init__(self, sessions: FakeLoginSessions) -> None:
        self._sessions = sessions

    async def find_user(self, email: str) -> object | None:
        return ASKER.user_id if email == "alex@example.test" else None

    async def add_login_link(self, user_id: object, token_hash: str, expires_at: object) -> None:
        self._sessions.links[token_hash] = ASKER


def _dev_client(enabled: bool, email: str = "alex@example.test") -> TestClient:
    sessions = FakeLoginSessions()
    log_in = LogIn(sessions)
    issue = IssueLoginLink(_OneUserAdmin(sessions))  # type: ignore[arg-type]
    access = Access(
        log_in=log_in,
        authenticate=Authenticate(sessions),
        log_out=LogOut(sessions),
        audiences=FakeAudienceDirectory({(ASKER.scope.tenant_id, ASKER.user_id): AUDIENCE}),
        candidate="Sam Rivera",
        secure_cookie=False,
        dev_log_in=DevLogIn(issue, log_in, email) if enabled else None,
    )
    app = build_http_app(
        check_readiness=CheckReadiness([]),
        cors_allowed_origins=[],
        on_shutdown=_noop,
        access=access,
    )
    return TestClient(app)


def test_dev_login_does_not_exist_unless_configured() -> None:
    assert _dev_client(enabled=False).post("/api/dev-login").status_code == 404


def test_dev_login_signs_in_the_configured_person_with_a_real_session() -> None:
    client = _dev_client(enabled=True)
    response = client.post("/api/dev-login")
    assert response.status_code == 200
    assert response.json()["name"] == AUDIENCE.person
    assert "httponly" in response.headers["set-cookie"].lower()
    assert client.get("/api/me").status_code == 200


def test_dev_login_for_an_unknown_person_says_what_to_do() -> None:
    response = _dev_client(enabled=True, email="nobody@example.test").post("/api/dev-login")
    assert response.status_code == 503
    assert "DEV_LOGIN_EMAIL" in response.json()["detail"]


def test_usage_needs_a_login_and_shows_the_persons_counts_against_the_limits() -> None:
    assert _client(Harness(GOOD), logged_in=False).get("/api/usage").status_code == 401
    body = _client(Harness(GOOD)).get("/api/usage").json()
    assert body["questions_today"] == 2
    assert body["questions_per_day"] == LIMITS.questions_per_day
    assert set(body) == {
        "questions_last_minute",
        "questions_per_minute",
        "questions_today",
        "questions_per_day",
        "spend_today_usd",
        "daily_spend_limit_usd",
        "resets_at",
    }


class _UnreachableSessions(FakeLoginSessions):
    async def resolve(self, session_hash: str) -> Asker | None:
        raise ConnectionRefusedError("database down")


def test_an_unreachable_database_is_a_503_not_a_crash() -> None:
    sessions = _UnreachableSessions()
    access = Access(
        log_in=LogIn(sessions),
        authenticate=Authenticate(sessions),
        log_out=LogOut(sessions),
        audiences=FakeAudienceDirectory({}),
        candidate="Sam Rivera",
        secure_cookie=False,
    )
    app = build_http_app(
        check_readiness=CheckReadiness([]),
        cors_allowed_origins=[],
        on_shutdown=_noop,
        access=access,
        unavailable_errors=(OSError,),
    )
    client = TestClient(app, raise_server_exceptions=False)
    client.cookies.set(SESSION_COOKIE, "a-session")
    response = client.get("/api/me")
    assert response.status_code == 503
    assert "not reachable" in response.json()["detail"]
