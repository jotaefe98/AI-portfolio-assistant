"""Entry point: `python -m portfolio`. Fails fast if the config is invalid."""

import sys

import uvicorn
from pydantic import ValidationError

from portfolio.config import AssistantSettings, LimitSettings, ModelSettings, Settings
from portfolio.logs import configure_logging
from portfolio.main import create_app


def main() -> None:
    try:
        # Values come from the environment.
        settings = Settings()
        assistant = AssistantSettings()
        models = ModelSettings()
        limits = LimitSettings()
    except ValidationError as exc:
        fields = ", ".join(".".join(map(str, err["loc"])).upper() for err in exc.errors())
        sys.exit(f"Invalid configuration, check these env vars: {fields}")
    configure_logging(settings.log_level)
    uvicorn.run(
        create_app(settings, assistant, models, limits),
        host="0.0.0.0",  # inside a container, the platform controls exposure
        port=settings.port,
        log_config=None,  # keep our JSON logging
        timeout_graceful_shutdown=10,
    )


if __name__ == "__main__":
    main()
