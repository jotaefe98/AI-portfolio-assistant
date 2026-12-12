"""Inbound adapter: the HTTP API."""

from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from portfolio.application.health import CheckReadiness


class LiveResponse(BaseModel):
    status: str


class ReadyResponse(BaseModel):
    status: str
    checks: dict[str, str]


def build_http_app(
    *,
    check_readiness: CheckReadiness,
    cors_allowed_origins: Sequence[str],
    on_shutdown: Callable[[], Awaitable[None]],
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await on_shutdown()

    app = FastAPI(title="AI Portfolio Assistant", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cors_allowed_origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/health")
    async def live() -> LiveResponse:
        """The process is up. Does not touch any dependency."""
        return LiveResponse(status="ok")

    @app.get("/health/ready", responses={503: {"model": ReadyResponse}})
    async def ready(response: Response) -> ReadyResponse:
        """Every dependency is reachable; 503 otherwise."""
        readiness = await check_readiness.execute()
        if not readiness.ready:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadyResponse(
            status="ok" if readiness.ready else "unavailable",
            checks={c.name: "ok" if c.healthy else "down" for c in readiness.checks},
        )

    return app
