"""Admin process: run database migrations (same image as the API, separate process).

    python -m portfolio.migrate upgrade          # to the latest version
    python -m portfolio.migrate downgrade -1     # undo the last migration
    python -m portfolio.migrate current          # show the database's version
    python -m portfolio.migrate history          # list all migrations

Connects as the table owner (MIGRATION_DATABASE_URL), never as the API's role.
"""

import argparse
import sys

from alembic import command
from alembic.config import Config
from pydantic import ValidationError

from portfolio.config import MigrationSettings
from portfolio.logs import configure_logging

# "package:folder" lets Alembic find the migrations inside the installed package.
SCRIPT_LOCATION = "portfolio.adapters.outbound.db:migrations"


def alembic_config(database_url: str) -> Config:
    config = Config()
    config.set_main_option("script_location", SCRIPT_LOCATION)
    config.attributes["database_url"] = database_url
    return config


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m portfolio.migrate")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("upgrade").add_argument("revision", nargs="?", default="head")
    actions.add_parser("downgrade").add_argument("revision")
    actions.add_parser("current")
    actions.add_parser("history")
    args = parser.parse_args(argv)

    try:
        settings = MigrationSettings()  # values come from the environment
    except ValidationError:
        sys.exit("Invalid configuration, check this env var: MIGRATION_DATABASE_URL")
    configure_logging("INFO")

    config = alembic_config(str(settings.migration_database_url))
    match args.action:
        case "upgrade":
            command.upgrade(config, args.revision)
        case "downgrade":
            command.downgrade(config, args.revision)
        case "current":
            command.current(config, verbose=True)
        case "history":
            command.history(config, verbose=True)


if __name__ == "__main__":
    main()
