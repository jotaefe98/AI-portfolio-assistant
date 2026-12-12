from fastapi.testclient import TestClient

from portfolio.adapters.inbound.http.app import build_http_app
from portfolio.application.health import CheckReadiness
from tests.fakes import FakeProbe


async def _noop() -> None:
    return None


def _client(*, db_healthy: bool) -> TestClient:
    app = build_http_app(
        check_readiness=CheckReadiness([FakeProbe("database", healthy=db_healthy)]),
        cors_allowed_origins=["http://localhost:5173"],
        on_shutdown=_noop,
    )
    return TestClient(app)


def test_live_never_touches_dependencies() -> None:
    response = _client(db_healthy=False).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "broken on purpose"}


def test_ready_reports_each_dependency() -> None:
    response = _client(db_healthy=True).get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok"}}


def test_ready_returns_503_when_a_dependency_is_down() -> None:
    response = _client(db_healthy=False).get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "checks": {"database": "down"}}


def test_cors_allows_only_configured_origins() -> None:
    client = _client(db_healthy=True)
    allowed = client.get("/health", headers={"Origin": "http://localhost:5173"})
    blocked = client.get("/health", headers={"Origin": "https://evil.example"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in blocked.headers
