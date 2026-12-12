"""Inbound adapter: the HTTP API."""

from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from portfolio.application.ask import MAX_QUESTION_CHARS, AskQuestion, SessionNotFound
from portfolio.application.health import CheckReadiness
from portfolio.domain.model_usage import ModelCallFailed
from portfolio.domain.tenancy import Asker, UserNotInTenant

# Identifies the logged-in user from the request, or returns None. Login arrives with the
# access step; until one is configured, the ask endpoint is not served at all.
Authenticate = Callable[[Request], Awaitable[Asker | None]]


class LiveResponse(BaseModel):
    status: str


class ReadyResponse(BaseModel):
    status: str
    checks: dict[str, str]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)
    # Omit to start a new conversation; send the returned one to continue it.
    session_id: UUID | None = None


class CitationResponse(BaseModel):
    chunk_id: UUID
    document_title: str
    source: str
    quote: str


class AskResponse(BaseModel):
    session_id: UUID
    answered: bool
    answer: str
    confidence: str
    citations: list[CitationResponse]


def build_http_app(
    *,
    check_readiness: CheckReadiness,
    cors_allowed_origins: Sequence[str],
    on_shutdown: Callable[[], Awaitable[None]],
    ask: AskQuestion | None = None,
    authenticate: Authenticate | None = None,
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

    if ask is not None and authenticate is not None:
        _add_ask_route(app, ask, authenticate)
    return app


def _add_ask_route(app: FastAPI, ask: AskQuestion, authenticate: Authenticate) -> None:
    async def current_asker(request: Request) -> Asker:
        asker = await authenticate(request)
        if asker is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in.")
        return asker

    @app.post("/api/ask", responses={401: {}, 404: {}, 503: {}})
    async def ask_question(
        body: AskRequest, asker: Annotated[Asker, Depends(current_asker)]
    ) -> AskResponse:
        """Answers a question with a grounded, cited answer. The tenant and user come from
        the login, never from the body."""
        try:
            result = await ask.execute(asker, body.question, body.session_id)
        except UserNotInTenant:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in.") from None
        except SessionNotFound:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found.") from None
        except ModelCallFailed:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "The assistant is temporarily unavailable. Please try again.",
            ) from None
        answer = result.answer
        return AskResponse(
            session_id=result.session_id,
            answered=answer.answered,
            answer=answer.text,
            confidence=answer.confidence.value,
            citations=[
                CitationResponse(
                    chunk_id=c.chunk.id,
                    document_title=c.chunk.document_title,
                    source=c.chunk.source,
                    quote=c.quote,
                )
                for c in answer.citations
            ],
        )
