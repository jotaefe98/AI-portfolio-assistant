from decimal import Decimal

import pytest
from pydantic import ValidationError

from portfolio.config import (
    AssistantSettings,
    DevLoginSettings,
    LimitSettings,
    ModelSettings,
    Settings,
    check_dev_login,
)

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


def test_reads_the_model_names(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CHAT_MODEL", "provider/chat")
    monkeypatch.setenv("EMBEDDING_MODEL", "provider/embedding")
    assert ModelSettings().chat_model == "provider/chat"


def test_missing_model_names_fail_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CHAT_MODEL", raising=False)
    monkeypatch.setenv("EMBEDDING_MODEL", "provider/embedding")
    with pytest.raises(ValidationError):
        ModelSettings()


def test_the_candidate_name_is_required_and_cookies_are_secure_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CANDIDATE_NAME", raising=False)
    with pytest.raises(ValidationError):
        AssistantSettings()
    monkeypatch.setenv("CANDIDATE_NAME", "Sam Example")
    assert AssistantSettings().secure_cookie is True


def test_limits_have_defaults_and_can_be_overridden(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIMIT_GLOBAL_DAILY_USD", "1.25")
    limits = LimitSettings().to_limits()
    assert limits.global_daily_usd == Decimal("1.25")
    assert limits.questions_per_minute == 5


def test_a_zero_spend_cap_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIMIT_USER_DAILY_USD", "0")
    with pytest.raises(ValidationError):
        LimitSettings()


def test_dev_login_is_off_by_default_and_refused_with_secure_cookies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CANDIDATE_NAME", "Sam Example")
    monkeypatch.delenv("DEV_LOGIN_EMAIL", raising=False)
    check_dev_login(DevLoginSettings(), AssistantSettings())  # off: nothing to check

    monkeypatch.setenv("DEV_LOGIN_EMAIL", "alex@example.test")
    monkeypatch.setenv(
        "DEV_ADMIN_DATABASE_URL", "postgresql+asyncpg://owner:pw@localhost:5432/portfolio"
    )
    with pytest.raises(ValueError, match="SECURE_COOKIE"):
        check_dev_login(DevLoginSettings(), AssistantSettings())  # secure by default

    monkeypatch.setenv("SECURE_COOKIE", "false")
    check_dev_login(DevLoginSettings(), AssistantSettings())


def test_dev_login_needs_the_owner_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CANDIDATE_NAME", "Sam Example")
    monkeypatch.setenv("SECURE_COOKIE", "false")
    monkeypatch.setenv("DEV_LOGIN_EMAIL", "alex@example.test")
    monkeypatch.delenv("DEV_ADMIN_DATABASE_URL", raising=False)
    with pytest.raises(ValueError, match="DEV_ADMIN_DATABASE_URL"):
        check_dev_login(DevLoginSettings(), AssistantSettings())
