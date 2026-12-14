"""All configuration comes from environment variables, validated once at startup."""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, HttpUrl, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from portfolio.domain.limits import Limits


def _require_async_driver(url: PostgresDsn) -> PostgresDsn:
    if url.scheme != "postgresql+asyncpg":
        raise ValueError("must start with postgresql+asyncpg://")
    return url


# A Postgres URL that uses the async driver the app is built on.
AsyncPostgresDsn = Annotated[PostgresDsn, AfterValidator(_require_async_driver)]


class Settings(BaseSettings):
    """Configuration of the API process."""

    model_config = SettingsConfigDict(frozen=True)

    database_url: AsyncPostgresDsn
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    # Comma-separated list of frontend origins allowed to call the API from a browser.
    cors_allowed_origins: Annotated[tuple[str, ...], NoDecode] = ()

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return tuple(origin.strip() for origin in value.split(",") if origin.strip())
        return value


class MigrationSettings(BaseSettings):
    """Configuration of the migration process. It connects as the table owner."""

    model_config = SettingsConfigDict(frozen=True)

    migration_database_url: AsyncPostgresDsn


class ModelSettings(BaseSettings):
    """Which models to call. Names follow LiteLLM's "provider/model" form.

    The provider's key is read separately by the model library (e.g. GEMINI_API_KEY) and
    never passes through this object.
    """

    model_config = SettingsConfigDict(frozen=True)

    chat_model: str = Field(min_length=1)
    embedding_model: str = Field(min_length=1)
    # Longest one model call may take before it counts as failed.
    model_timeout_seconds: float = Field(default=20.0, gt=0, le=300)


class AssistantSettings(BaseSettings):
    """How the assistant behaves for the people who use it."""

    model_config = SettingsConfigDict(frozen=True)

    # Whose career the assistant presents.
    candidate_name: str = Field(min_length=1)
    # Where someone without a login link can ask the candidate for access (a public profile
    # such as LinkedIn). Shown on the login page; without it, the page names no contact.
    contact_url: HttpUrl | None = None
    # Send the login cookie over HTTPS only. Set to false only for local plain-HTTP runs.
    secure_cookie: bool = True


class DevLoginSettings(BaseSettings):
    """Local development only: sign in as one fixed person without a login link.

    Off unless DEV_LOGIN_EMAIL is set. It needs the owner connection to issue the login
    link it redeems at once, and it never runs with HTTPS-only cookies, which every
    deployed environment uses (see `check_dev_login`).
    """

    model_config = SettingsConfigDict(frozen=True)

    dev_login_email: str | None = None
    dev_admin_database_url: AsyncPostgresDsn | None = None

    @property
    def enabled(self) -> bool:
        return bool(self.dev_login_email)


def check_dev_login(dev: DevLoginSettings, assistant: AssistantSettings) -> None:
    """Refuses a dev login that could reach a deployed environment."""
    if not dev.enabled:
        return
    if assistant.secure_cookie:
        raise ValueError(
            "DEV_LOGIN_EMAIL is for local plain-HTTP runs only; it cannot be used with "
            "SECURE_COOKIE=true"
        )
    if dev.dev_admin_database_url is None:
        raise ValueError("DEV_LOGIN_EMAIL needs DEV_ADMIN_DATABASE_URL")


class LimitSettings(BaseSettings):
    """Rate limits and spend caps (USD), read from LIMIT_* env vars. Days and months are UTC."""

    model_config = SettingsConfigDict(frozen=True, env_prefix="LIMIT_")

    questions_per_minute: int = Field(default=5, ge=1)
    questions_per_day: int = Field(default=60, ge=1)
    user_daily_usd: Decimal = Field(default=Decimal("0.50"), gt=0)
    tenant_daily_usd: Decimal = Field(default=Decimal("2.00"), gt=0)
    global_daily_usd: Decimal = Field(default=Decimal("5.00"), gt=0)
    global_monthly_usd: Decimal = Field(default=Decimal("30.00"), gt=0)

    def to_limits(self) -> Limits:
        return Limits(
            questions_per_minute=self.questions_per_minute,
            questions_per_day=self.questions_per_day,
            user_daily_usd=self.user_daily_usd,
            tenant_daily_usd=self.tenant_daily_usd,
            global_daily_usd=self.global_daily_usd,
            global_monthly_usd=self.global_monthly_usd,
        )


class AnalyticsSettings(BaseSettings):
    """Product analytics (PostHog). Without a key, analytics is off and nothing is sent."""

    model_config = SettingsConfigDict(frozen=True, env_prefix="POSTHOG_")

    api_key: str | None = None
    # The EU instance, so events stay in the EU (GDPR).
    host: str = "https://eu.i.posthog.com"
