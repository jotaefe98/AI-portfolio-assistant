"""Inbound adapter: the HTTP API."""

from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from portfolio.application.access import Authenticate, LogIn, LogOut
from portfolio.application.ask import MAX_QUESTION_CHARS, AskQuestion, SessionNotFound
from portfolio.application.health import CheckReadiness
from portfolio.application.ports import AudienceDirectory
from portfolio.domain.access import SESSION_LIFETIME, InvalidLogin
from portfolio.domain.limits import LimitReached
from portfolio.domain.model_usage import ModelCallFailed
from portfolio.domain.tenancy import Asker, UserNotInTenant

SESSION_COOKIE = "portfolio_session"


@dataclass(frozen=True, slots=True)
class Access:
    """What the login routes need. Without it, no route that needs a login is served."""

    log_in: LogIn
    authenticate: Authenticate
    log_out: LogOut
    audiences: AudienceDirectory
    # Send the cookie over HTTPS only. Off only for local development over plain HTTP.
    secure_cookie: bool = True


class LiveResponse(BaseModel):
    status: str


class ReadyResponse(BaseModel):
    status: str
    checks: dict[str, str]


class LoginRequest(BaseModel):
    # The token from the login link (it travels in the link's fragment, then in this body).
    token: str = Field(min_length=1, max_length=200)


class MeResponse(BaseModel):
    name: str
    company: str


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
    access: Access | None = None,
    ask: AskQuestion | None = None,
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
        # The login cookie must travel with the frontend's requests.
        allow_credentials=True,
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

    if access is not None:
        current_asker = _add_access_routes(app, access)
        if ask is not None:
            _add_ask_route(app, ask, current_asker)
    return app


CurrentAsker = Callable[[Request], Awaitable[Asker]]


def _add_access_routes(app: FastAPI, access: Access) -> CurrentAsker:
    async def current_asker(request: Request) -> Asker:
        asker = await access.authenticate.execute(request.cookies.get(SESSION_COOKIE))
        if asker is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in.")
        return asker

    async def me_of(asker: Asker) -> MeResponse:
        audience = await access.audiences.get(asker.scope, asker.user_id)
        if audience is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in.")
        # Name and company only: the context notes never leave the server.
        return MeResponse(name=audience.person, company=audience.company)

    @app.post("/api/login", responses={401: {}})
    async def log_in(body: LoginRequest, response: Response) -> MeResponse:
        """Exchanges a one-time login link token for a login session cookie."""
        try:
            logged_in = await access.log_in.execute(body.token)
        except InvalidLogin:
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "This login link is not valid. It may have been used or have expired.",
            ) from None
        response.set_cookie(
            SESSION_COOKIE,
            logged_in.session_token,
            max_age=int(SESSION_LIFETIME.total_seconds()),
            httponly=True,  # page scripts cannot read it
            secure=access.secure_cookie,
            samesite="lax",  # other sites cannot make the browser send it with a POST
        )
        return await me_of(logged_in.asker)

    @app.get("/api/me", responses={401: {}})
    async def me(asker: Annotated[Asker, Depends(current_asker)]) -> MeResponse:
        """Who is logged in, to greet them."""
        return await me_of(asker)

    @app.post("/api/logout", status_code=status.HTTP_204_NO_CONTENT)
    async def log_out(request: Request, response: Response) -> None:
        token = request.cookies.get(SESSION_COOKIE)
        if token:
            await access.log_out.execute(token)
        response.delete_cookie(
            SESSION_COOKIE, httponly=True, secure=access.secure_cookie, samesite="lax"
        )

    return current_asker


def _add_ask_route(app: FastAPI, ask: AskQuestion, current_asker: CurrentAsker) -> None:
    @app.post("/api/ask", responses={401: {}, 404: {}, 429: {}, 503: {}})
    async def ask_question(
        body: AskRequest, asker: Annotated[Asker, Depends(current_asker)]
    ) -> AskResponse:
        """Answers a question with a grounded, cited answer. The tenant and user come from
        the login, never from the body."""
        try:
            result = await ask.execute(asker, body.question, body.session_id)
        except UserNotInTenant:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in.") from None
        except LimitReached as reached:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, reached.message) from None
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
