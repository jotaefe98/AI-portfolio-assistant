"""Composition root: the only place that knows every concrete adapter."""

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import create_async_engine

from portfolio.adapters.inbound.http.app import build_http_app
from portfolio.adapters.outbound.db.postgres_probe import PostgresProbe
from portfolio.application.health import CheckReadiness
from portfolio.config import Settings


def create_app(settings: Settings) -> FastAPI:
    engine = create_async_engine(str(settings.database_url), pool_pre_ping=True)
    return build_http_app(
        check_readiness=CheckReadiness(probes=[PostgresProbe(engine)]),
        cors_allowed_origins=settings.cors_allowed_origins,
        on_shutdown=engine.dispose,
    )
