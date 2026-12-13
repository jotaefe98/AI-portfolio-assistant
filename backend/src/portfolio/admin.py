"""Admin process: manage tenants and ingest documents (same image as the API).

    python -m portfolio.admin tenant create "Example Co" --note "Logistics start-up..."
    python -m portfolio.admin tenant list
    python -m portfolio.admin tenant note "Example Co" --note "..."
    python -m portfolio.admin tenant archive "Example Co"            # its users lose access
    python -m portfolio.admin user add alex@example.test --tenant "Example Co" --name Alex
    python -m portfolio.admin user note alex@example.test --note "..."
    python -m portfolio.admin login-link alex@example.test   # prints a link; Juan sends it
    python -m portfolio.admin ingest examples/corpus                 # shared with everyone
    python -m portfolio.admin ingest job-ad.md --tenant "Example Co"  # owned by one tenant
    python -m portfolio.admin eval-retrieval eval.json --tenant "Example Co"

Connects as the table owner (MIGRATION_DATABASE_URL): this is where tenants and documents
are written, which the API's role cannot do. Model calls go through the metered gateway,
so every embedding is priced and logged like any other model call.
"""

import argparse
import asyncio
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from portfolio.adapters.outbound.db.access_admin import PostgresAccessAdmin
from portfolio.adapters.outbound.db.chunk_search import PostgresChunkSearch
from portfolio.adapters.outbound.db.document_writer import PostgresDocumentWriter
from portfolio.adapters.outbound.db.tables import EMBEDDING_DIMENSIONS
from portfolio.adapters.outbound.db.tenant_directory import PostgresTenantDirectory
from portfolio.adapters.outbound.db.usage_log import PostgresUsageLog
from portfolio.application.access import IssueLoginLink, UnknownUser
from portfolio.application.evaluate_retrieval import EvaluateRetrieval
from portfolio.application.ingest import IngestDocument
from portfolio.application.model_gateway import ModelGateway
from portfolio.application.retrieve import RetrieveChunks
from portfolio.config import MigrationSettings, ModelSettings
from portfolio.domain.evaluation import HIT_AT, EvalCase
from portfolio.domain.ingestion import InvalidSourceDocument, parse_source
from portfolio.domain.tenancy import TenantScope
from portfolio.logs import configure_logging

# The agreed bar for the retrieval eval set: hybrid search finds the right chunk in its top
# results for at least this share of questions.
MIN_HIT_RATE = 0.9

# Context notes steer answers; they are kept short (the database enforces the same cap).
MAX_NOTE_CHARS = 1_000

# Where login links point: the frontend's login page. The token goes in the URL fragment,
# which browsers never send to a server, so it stays out of access logs.
DEFAULT_APP_BASE_URL = "http://localhost:5173"


def _checked_note(note: str) -> str:
    if len(note) > MAX_NOTE_CHARS:
        sys.exit(f"The note is longer than {MAX_NOTE_CHARS} characters")
    return note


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
        chat=LiteLLMChatProvider(models.chat_model, models.model_timeout_seconds),
        embeddings=LiteLLMEmbeddingProvider(
            models.embedding_model, EMBEDDING_DIMENSIONS, models.model_timeout_seconds
        ),
        prices=PRICE_TABLE,
        usage_log=PostgresUsageLog(engine),
        timeout_seconds=models.model_timeout_seconds,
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


def _load_cases(path: Path) -> list[EvalCase]:
    try:
        data = json.loads(path.read_text())
        return [
            EvalCase(question=c["question"], source=c["source"], contains=c["contains"])
            for c in data["cases"]
        ]
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Cannot read the eval set {path}: {error}")


async def _evaluate(engine: AsyncEngine, path: Path, tenant_name: str, min_hit_rate: float) -> None:
    """Asks each question as the tenant, and reports how often the right chunk is in the
    top results for hybrid search and for each search alone. Fails below min_hit_rate."""
    cases = _load_cases(path)
    scope = await PostgresTenantDirectory(engine).find_by_name(tenant_name)
    if scope is None:
        sys.exit(f"No tenant named {tenant_name!r}")
    # As the owner, RLS does not apply here: the search's own tenant filter still does.
    retrieve = RetrieveChunks(_gateway(engine), PostgresChunkSearch(engine))
    report = await EvaluateRetrieval(retrieve).execute(cases, scope)

    def rank(position: int | None) -> str:
        return "-" if position is None else f"#{position}"

    print("Rank of the right chunk (- = not found):")
    print(f"{'hybrid':>6} {'meaning':>7} {'words':>5}  question")
    for r in report.results:
        print(
            f"{rank(r.hybrid):>6} {rank(r.meaning_only):>7} {rank(r.keywords_only):>5}  "
            f"{r.case.question}"
        )
    modes = (
        ("hybrid", "hybrid"),
        ("meaning only", "meaning_only"),
        ("keywords only", "keywords_only"),
    )
    for at in (1, HIT_AT):
        rates = ", ".join(f"{label} {report.hit_rate(mode, at):.0%}" for label, mode in modes)
        print(f"hit@{at}: {rates}")
    print(f"Required: hybrid hit@{HIT_AT} of at least {min_hit_rate:.0%}")
    if report.hit_rate("hybrid") < min_hit_rate:
        sys.exit(1)


async def _run(args: argparse.Namespace, database_url: str) -> None:
    engine = create_async_engine(database_url)
    try:
        directory = PostgresTenantDirectory(engine)
        access = PostgresAccessAdmin(engine)

        async def tenant(name: str) -> TenantScope:
            scope = await directory.find_by_name(name)
            if scope is None:
                sys.exit(f"No tenant named {name!r}")
            return scope

        async def user(email: str) -> UUID:
            user_id = await access.find_user(email)
            if user_id is None:
                sys.exit(f"No user with email {email!r}. Add it first: user add")
            return user_id

        match args.action:
            case "tenant" if args.tenant_action == "create":
                note = _checked_note(args.note)
                if await directory.find_by_name(args.name):
                    sys.exit(f"A tenant named {args.name!r} already exists")
                scope = await directory.create(args.name, note)
                print(f"created tenant {args.name!r} ({scope.tenant_id})")
            case "tenant" if args.tenant_action == "note":
                await access.set_tenant_note(await tenant(args.name), _checked_note(args.note))
                print(f"updated the note of tenant {args.name!r}")
            case "tenant" if args.tenant_action == "archive":
                await access.archive_tenant(await tenant(args.name))
                print(f"archived tenant {args.name!r}: its users can no longer log in")
            case "tenant":
                for name in await directory.list_names():
                    print(name)
            case "user" if args.user_action == "add":
                if await access.find_user(args.email):
                    sys.exit(f"A user with email {args.email!r} already exists")
                expires_at = datetime.now(UTC) + timedelta(days=args.days) if args.days else None
                await access.add_user(
                    await tenant(args.tenant),
                    args.email,
                    args.name,
                    _checked_note(args.note),
                    expires_at,
                )
                until = f" until {expires_at:%Y-%m-%d}" if expires_at else ""
                print(f"added {args.email} to tenant {args.tenant!r}{until}")
            case "user":
                await access.set_user_note(await user(args.email), _checked_note(args.note))
                print(f"updated the note of {args.email}")
            case "login-link":
                try:
                    link = await IssueLoginLink(access).execute(args.email)
                except UnknownUser:
                    sys.exit(f"No user with email {args.email!r}. Add it first: user add")
                base_url = os.environ.get("APP_BASE_URL", DEFAULT_APP_BASE_URL).rstrip("/")
                print(f"{base_url}/login#token={link.token}")
                print(
                    f"Works on any device until {link.expires_at:%Y-%m-%d %H:%M} UTC."
                    " Send it yourself."
                )
            case "ingest":
                await _ingest(engine, Path(args.path), args.tenant)
            case "eval-retrieval":
                await _evaluate(engine, Path(args.path), args.tenant, args.min_hit_rate)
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
    tenant_note = tenant_actions.add_parser("note", help="replace a tenant's context note")
    tenant_note.add_argument("name")
    tenant_note.add_argument("--note", required=True)
    archive = tenant_actions.add_parser("archive", help="end access for a tenant's users")
    archive.add_argument("name")

    user = actions.add_parser("user", help="add allowed users or set their notes")
    user_actions = user.add_subparsers(dest="user_action", required=True)
    add = user_actions.add_parser("add")
    add.add_argument("email")
    add.add_argument("--tenant", required=True, help="the company this person belongs to")
    add.add_argument("--name", required=True, help="how the assistant refers to them")
    add.add_argument("--note", default="", help="who they are and why they are asking")
    add.add_argument("--days", type=int, help="access expires after this many days")
    user_note = user_actions.add_parser("note", help="replace a user's context note")
    user_note.add_argument("email")
    user_note.add_argument("--note", required=True)

    login_link = actions.add_parser("login-link", help="create a login link")
    login_link.add_argument("email")

    ingest = actions.add_parser("ingest", help="ingest a Markdown file or a folder of them")
    ingest.add_argument("path")
    ingest.add_argument("--tenant", help="owner tenant's name; omit for shared documents")

    evaluate = actions.add_parser("eval-retrieval", help="measure retrieval on an eval set")
    evaluate.add_argument("path")
    evaluate.add_argument("--tenant", required=True, help="ask the questions as this tenant")
    evaluate.add_argument("--min-hit-rate", type=float, default=MIN_HIT_RATE)
    args = parser.parse_args(argv)

    try:
        settings = MigrationSettings()
    except ValidationError:
        sys.exit("Invalid configuration, check this env var: MIGRATION_DATABASE_URL")
    configure_logging("WARNING")
    asyncio.run(_run(args, str(settings.migration_database_url)))


if __name__ == "__main__":
    main()
