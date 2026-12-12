"""The ask endpoint, with fake adapters behind the real use case."""

import json
from uuid import uuid4

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from portfolio.adapters.inbound.http.app import build_http_app
from portfolio.application.ask import Asker
from portfolio.application.health import CheckReadiness
from tests.fakes import FakeChatProvider
from tests.unit.test_ask import ASKER, CHUNK, GOOD, Harness


async def _noop() -> None:
    return None


def _client(harness: Harness | None, asker: Asker | None = ASKER) -> TestClient:
    async def authenticate(_: Request) -> Asker | None:
        return asker

    app = build_http_app(
        check_readiness=CheckReadiness([]),
        cors_allowed_origins=[],
        on_shutdown=_noop,
        ask=harness.ask if harness else None,
        authenticate=authenticate if harness else None,
    )
    return TestClient(app)


def test_without_a_login_method_the_endpoint_does_not_exist() -> None:
    response = _client(None).post("/api/ask", json={"question": "Hi"})
    assert response.status_code == 404


def test_an_anonymous_request_is_refused() -> None:
    response = _client(Harness(GOOD), asker=None).post("/api/ask", json={"question": "Hi"})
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
