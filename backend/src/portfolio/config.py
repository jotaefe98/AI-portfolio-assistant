"""All configuration comes from environment variables, validated once at startup."""

from typing import Annotated, Literal

from pydantic import AfterValidator, Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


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
