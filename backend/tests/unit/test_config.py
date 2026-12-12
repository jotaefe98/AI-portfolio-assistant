import pytest
from pydantic import ValidationError

from portfolio.config import Settings

VALID_URL = "postgresql+asyncpg://user:pw@localhost:5432/app"


def test_reads_values_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", VALID_URL)
    monkeypatch.setenv("PORT", "9000")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://a.test, http://b.test")
    settings = Settings()
    assert settings.port == 9000
    assert settings.cors_allowed_origins == ("http://a.test", "http://b.test")


def test_missing_database_url_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings()


def test_rejects_a_sync_driver(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pw@localhost:5432/app")
    with pytest.raises(ValidationError):
        Settings()
