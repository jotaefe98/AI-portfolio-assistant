"""Composition root: the only place that knows every concrete adapter."""

from fastapi import FastAPI
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.ext.asyncio import create_async_engine

from portfolio.adapters.inbound.http.app import Access, build_http_app
from portfolio.adapters.outbound.analytics.posthog_analytics import PostHogAnalytics
from portfolio.adapters.outbound.db.access_admin import PostgresAccessAdmin
from portfolio.adapters.outbound.db.audience_directory import PostgresAudienceDirectory
from portfolio.adapters.outbound.db.chat_history import PostgresChatHistory
from portfolio.adapters.outbound.db.chat_session_repository import (
    PostgresChatSessionRepository,
)
from portfolio.adapters.outbound.db.chunk_search import PostgresChunkSearch
from portfolio.adapters.outbound.db.login_sessions import PostgresLoginSessions
from portfolio.adapters.outbound.db.postgres_probe import PostgresProbe
from portfolio.adapters.outbound.db.tables import EMBEDDING_DIMENSIONS
from portfolio.adapters.outbound.db.usage_counter import PostgresUsageCounter
from portfolio.adapters.outbound.db.usage_log import PostgresUsageLog
from portfolio.adapters.outbound.llm.litellm_providers import (
    LiteLLMChatProvider,
    LiteLLMEmbeddingProvider,
)
from portfolio.adapters.outbound.llm.prices import PRICE_TABLE
from portfolio.application.access import Authenticate, DevLogIn, IssueLoginLink, LogIn, LogOut
from portfolio.application.ask import AskQuestion
from portfolio.application.chats import DeleteChat, ListChats, OpenChat
from portfolio.application.health import CheckReadiness
from portfolio.application.limits import CheckLimits, ShowUsage
from portfolio.application.model_gateway import ModelGateway
from portfolio.application.ports import Analytics, NoAnalytics
from portfolio.application.retrieve import RetrieveChunks
from portfolio.config import (
    AnalyticsSettings,
    AssistantSettings,
    DevLoginSettings,
    LimitSettings,
    ModelSettings,
    Settings,
)


def create_app(
    settings: Settings,
    assistant: AssistantSettings,
    models: ModelSettings,
    limits: LimitSettings,
    dev: DevLoginSettings | None = None,
    telemetry: AnalyticsSettings | None = None,
) -> FastAPI:
    engine = create_async_engine(str(settings.database_url), pool_pre_ping=True)
    engines = [engine]
    posthog = (
        PostHogAnalytics(telemetry.api_key, telemetry.host)
        if telemetry is not None and telemetry.api_key
        else None
    )
    analytics: Analytics = posthog or NoAnalytics()
    gateway = ModelGateway(
        chat=LiteLLMChatProvider(models.chat_model, models.model_timeout_seconds),
        embeddings=LiteLLMEmbeddingProvider(
            models.embedding_model, EMBEDDING_DIMENSIONS, models.model_timeout_seconds
        ),
        prices=PRICE_TABLE,
        usage_log=PostgresUsageLog(engine),
        timeout_seconds=models.model_timeout_seconds,
        analytics=analytics,
    )
    login_sessions = PostgresLoginSessions(engine)
    audiences = PostgresAudienceDirectory(engine)
    sessions = PostgresChatSessionRepository(engine)
    history = PostgresChatHistory(engine)
    ask = AskQuestion(
        candidate=assistant.candidate_name,
        gateway=gateway,
        retrieve=RetrieveChunks(gateway, PostgresChunkSearch(engine)),
        audiences=audiences,
        sessions=sessions,
        history=history,
        limits=CheckLimits(PostgresUsageCounter(engine), limits.to_limits()),
        analytics=analytics,
    )
    show_usage = ShowUsage(PostgresUsageCounter(engine), limits.to_limits())
    log_in = LogIn(login_sessions, analytics=analytics)
    dev_log_in = None
    if dev is not None and dev.enabled and dev.dev_admin_database_url and dev.dev_login_email:
        # Local development only (see DevLoginSettings): an owner connection to issue links.
        owner_engine = create_async_engine(str(dev.dev_admin_database_url), pool_pre_ping=True)
        engines.append(owner_engine)
        issue = IssueLoginLink(PostgresAccessAdmin(owner_engine))
        dev_log_in = DevLogIn(issue, log_in, dev.dev_login_email)

    async def dispose_engines() -> None:
        for each in engines:
            await each.dispose()
        if posthog is not None:
            posthog.close()  # send what is still queued

    access = Access(
        log_in=log_in,
        authenticate=Authenticate(login_sessions),
        log_out=LogOut(login_sessions),
        audiences=audiences,
        candidate=assistant.candidate_name,
        contact_url=str(assistant.contact_url) if assistant.contact_url else None,
        secure_cookie=assistant.secure_cookie,
        dev_log_in=dev_log_in,
    )
    return build_http_app(
        check_readiness=CheckReadiness(probes=[PostgresProbe(engine)]),
        cors_allowed_origins=settings.cors_allowed_origins,
        on_shutdown=dispose_engines,
        access=access,
        ask=ask,
        list_chats=ListChats(sessions),
        open_chat=OpenChat(sessions, history),
        delete_chat=DeleteChat(sessions),
        show_usage=show_usage,
        # Database unreachable (refused, dropped or timed out): 503, not a crash.
        unavailable_errors=(OperationalError, InterfaceError, OSError, TimeoutError),
    )
