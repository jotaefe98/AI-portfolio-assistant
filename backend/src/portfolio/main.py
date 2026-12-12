"""Composition root: the only place that knows every concrete adapter."""

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import create_async_engine

from portfolio.adapters.inbound.http.app import Access, build_http_app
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
from portfolio.application.access import Authenticate, LogIn, LogOut
from portfolio.application.ask import AskQuestion
from portfolio.application.chats import ListChats, OpenChat
from portfolio.application.health import CheckReadiness
from portfolio.application.limits import CheckLimits
from portfolio.application.model_gateway import ModelGateway
from portfolio.application.retrieve import RetrieveChunks
from portfolio.config import AssistantSettings, LimitSettings, ModelSettings, Settings


def create_app(
    settings: Settings,
    assistant: AssistantSettings,
    models: ModelSettings,
    limits: LimitSettings,
) -> FastAPI:
    engine = create_async_engine(str(settings.database_url), pool_pre_ping=True)
    gateway = ModelGateway(
        chat=LiteLLMChatProvider(models.chat_model),
        embeddings=LiteLLMEmbeddingProvider(models.embedding_model, EMBEDDING_DIMENSIONS),
        prices=PRICE_TABLE,
        usage_log=PostgresUsageLog(engine),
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
    )
    access = Access(
        log_in=LogIn(login_sessions),
        authenticate=Authenticate(login_sessions),
        log_out=LogOut(login_sessions),
        audiences=audiences,
        secure_cookie=assistant.secure_cookie,
    )
    return build_http_app(
        check_readiness=CheckReadiness(probes=[PostgresProbe(engine)]),
        cors_allowed_origins=settings.cors_allowed_origins,
        on_shutdown=engine.dispose,
        access=access,
        ask=ask,
        list_chats=ListChats(sessions),
        open_chat=OpenChat(sessions, history),
    )
