"""Admin process: manage tenants and ingest documents (same image as the API).

    python -m portfolio.admin tenant create "Example Co" --note "Logistics start-up..."
    python -m portfolio.admin tenant list
    python -m portfolio.admin ingest examples/corpus                 # shared with everyone
    python -m portfolio.admin ingest job-ad.md --tenant "Example Co"  # owned by one tenant

Connects as the table owner (MIGRATION_DATABASE_URL): this is where tenants and documents
are written, which the API's role cannot do. Model calls go through the metered gateway,
so every embedding is priced and logged like any other model call.
"""

import argparse
import asyncio
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from portfolio.adapters.outbound.db.document_writer import PostgresDocumentWriter
from portfolio.adapters.outbound.db.tables import EMBEDDING_DIMENSIONS
from portfolio.adapters.outbound.db.tenant_directory import PostgresTenantDirectory
from portfolio.adapters.outbound.db.usage_log import PostgresUsageLog
from portfolio.application.ingest import IngestDocument
from portfolio.application.model_gateway import ModelGateway
from portfolio.config import MigrationSettings, ModelSettings
from portfolio.domain.ingestion import InvalidSourceDocument, parse_source
from portfolio.logs import configure_logging

# Tenant notes steer answers; they are kept short (the database enforces the same cap).
MAX_NOTE_CHARS = 1_000


def _source_files(path: Path) -> list[tuple[Path, str]]:
    """(file, source name) pairs. The source name is the path relative to the argument,
    so re-ingesting the same folder updates the same documents."""
    if path.is_file():
        return [(path, path.name)]
    if path.is_dir():
        return [(file, file.relative_to(path).as_posix()) for file in sorted(path.rglob("*.md"))]
    sys.exit(f"Not found: {path}")


def _gateway(engine: AsyncEngine) -> ModelGateway:
    # Imported here: the model library is slow to import and only this command needs it.
    from portfolio.adapters.outbound.llm.litellm_providers import (
        LiteLLMChatProvider,
        LiteLLMEmbeddingProvider,
    )
    from portfolio.adapters.outbound.llm.prices import PRICE_TABLE

    try:
        models = ModelSettings()
    except ValidationError:
        sys.exit("Invalid configuration, check these env vars: CHAT_MODEL, EMBEDDING_MODEL")
    return ModelGateway(
        chat=LiteLLMChatProvider(models.chat_model),
        embeddings=LiteLLMEmbeddingProvider(models.embedding_model, EMBEDDING_DIMENSIONS),
        prices=PRICE_TABLE,
        usage_log=PostgresUsageLog(engine),
    )


async def _ingest(engine: AsyncEngine, path: Path, tenant_name: str | None) -> None:
    owner = None
    if tenant_name:
        owner = await PostgresTenantDirectory(engine).find_by_name(tenant_name)
        if owner is None:
            sys.exit(f"No tenant named {tenant_name!r}. Create it first: tenant create")

    files = _source_files(path)
    try:
        documents = [parse_source(file.read_text(), source) for file, source in files]
    except InvalidSourceDocument as error:
        sys.exit(f"Nothing ingested. {error}")
    if not documents:
        sys.exit(f"No .md files in {path}")

    ingest = IngestDocument(_gateway(engine), PostgresDocumentWriter(engine))
    scope = f"tenant {tenant_name!r}" if tenant_name else "shared"
    for document in documents:
        result = await ingest.execute(document, owner)
        print(f"{result.outcome.value:<9} {result.source} ({result.chunks} chunks, {scope})")


async def _run(args: argparse.Namespace, database_url: str) -> None:
    engine = create_async_engine(database_url)
    try:
        directory = PostgresTenantDirectory(engine)
        match args.action:
            case "tenant" if args.tenant_action == "create":
                if len(args.note) > MAX_NOTE_CHARS:
                    sys.exit(f"The note is longer than {MAX_NOTE_CHARS} characters")
                if await directory.find_by_name(args.name):
                    sys.exit(f"A tenant named {args.name!r} already exists")
                scope = await directory.create(args.name, args.note)
                print(f"created tenant {args.name!r} ({scope.tenant_id})")
            case "tenant":
                for name in await directory.list_names():
                    print(name)
            case "ingest":
                await _ingest(engine, Path(args.path), args.tenant)
    finally:
        await engine.dispose()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m portfolio.admin")
    actions = parser.add_subparsers(dest="action", required=True)

    tenant = actions.add_parser("tenant", help="create or list tenants")
    tenant_actions = tenant.add_subparsers(dest="tenant_action", required=True)
    create = tenant_actions.add_parser("create")
    create.add_argument("name")
    create.add_argument("--note", default="", help="context note that steers answers")
    tenant_actions.add_parser("list")

    ingest = actions.add_parser("ingest", help="ingest a Markdown file or a folder of them")
    ingest.add_argument("path")
    ingest.add_argument("--tenant", help="owner tenant's name; omit for shared documents")
    args = parser.parse_args(argv)

    try:
        settings = MigrationSettings()
    except ValidationError:
        sys.exit("Invalid configuration, check this env var: MIGRATION_DATABASE_URL")
    configure_logging("WARNING")
    asyncio.run(_run(args, str(settings.migration_database_url)))


if __name__ == "__main__":
    main()
