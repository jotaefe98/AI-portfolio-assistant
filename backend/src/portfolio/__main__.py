"""Entry point: `python -m portfolio`. Fails fast if the config is invalid."""

import logging
import sys

import uvicorn
from pydantic import ValidationError

from portfolio.config import (
    AnalyticsSettings,
    AssistantSettings,
    DevLoginSettings,
    LimitSettings,
    ModelSettings,
    Settings,
    check_dev_login,
)
from portfolio.logs import configure_logging
from portfolio.main import create_app


def main() -> None:
    try:
        # Values come from the environment.
        settings = Settings()
        assistant = AssistantSettings()
        models = ModelSettings()
        limits = LimitSettings()
        dev = DevLoginSettings()
        telemetry = AnalyticsSettings()
    except ValidationError as exc:
        fields = ", ".join(".".join(map(str, err["loc"])).upper() for err in exc.errors())
        sys.exit(f"Invalid configuration, check these env vars: {fields}")
    try:
        check_dev_login(dev, assistant)
    except ValueError as exc:
        sys.exit(f"Invalid configuration: {exc}")
    configure_logging(settings.log_level)
    if dev.enabled:
        logging.getLogger(__name__).warning(
            "Dev login is on: anyone who can reach this API signs in as %s", dev.dev_login_email
        )
    uvicorn.run(
        create_app(settings, assistant, models, limits, dev, telemetry),
        host="0.0.0.0",  # inside a container, the platform controls exposure
        port=settings.port,
        log_config=None,  # keep our JSON logging
        timeout_graceful_shutdown=10,
    )


if __name__ == "__main__":
    main()
