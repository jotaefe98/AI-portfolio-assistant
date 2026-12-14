"""Inbound adapter: the HTTP API."""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from portfolio.application.access import (
    Authenticate,
    DevLogIn,
    LoggedIn,
    LogIn,
    LogOut,
    UnknownUser,
)
from portfolio.application.ask import MAX_QUESTION_CHARS, AskQuestion
from portfolio.application.chats import DeleteChat, ListChats, OpenChat
from portfolio.application.health import CheckReadiness
from portfolio.application.limits import ShowUsage
from portfolio.application.ports import AudienceDirectory
from portfolio.domain.access import SESSION_LIFETIME, InvalidLogin
from portfolio.domain.chat import CitedSource, MessageRecord, SessionNotFound, cite
from portfolio.domain.limits import LimitReached
from portfolio.domain.model_usage import ModelCallFailed
from portfolio.domain.tenancy import Asker, UserNotInTenant

SESSION_COOKIE = "portfolio_session"


_log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Access:
    """What the login routes need. Without it, no route that needs a login is served."""

    log_in: LogIn
    authenticate: Authenticate
    log_out: LogOut
    audiences: AudienceDirectory
    # Whose career the assistant presents (CANDIDATE_NAME).
    candidate: str
    # Where to ask for access without a link (CONTACT_URL), shown on the login page.
    contact_url: str | None = None
    # Send the cookie over HTTPS only. Off only for local development over plain HTTP.
    secure_cookie: bool = True
    # Local development only: sign in without a link. Without it, the route does not exist.
    dev_log_in: DevLogIn | None = None


class LiveResponse(BaseModel):
    status: str


class ReadyResponse(BaseModel):
    status: str
    checks: dict[str, str]


class LoginRequest(BaseModel):
    # The token from the login link (it travels in the link's fragment, then in this body).
    token: str = Field(min_length=1, max_length=200)


class WelcomeResponse(BaseModel):
    # What the login page shows before anyone signs in: whose portfolio this is, and where
    # to ask for access. Public by design; nothing about any tenant or person.
    candidate: str
    contact_url: str | None


class MeResponse(BaseModel):
    name: str
    # Whose career the assistant presents, so the app can name them.
    candidate: str


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)
    # Omit to start a new conversation; send the returned one to continue it.
    session_id: UUID | None = None


class CitationResponse(BaseModel):
    chunk_id: UUID
    document_title: str
    source: str
    quote: str
    # The document's kind, the section the quote comes from, and that section's text.
    # Empty for answers saved before they were kept.
    kind: str = ""
    section: str = ""
    context: str = ""


class UsageResponse(BaseModel):
    questions_last_minute: int
    questions_per_minute: int
    questions_today: int
    questions_per_day: int
    spend_today_usd: float
    daily_spend_limit_usd: float
    resets_at: datetime


class ChatSummaryResponse(BaseModel):
    id: UUID
    title: str
    updated_at: datetime


class MessageResponse(BaseModel):
    role: str
    text: str
    # Assistant messages only.
    answered: bool | None = None
    confidence: str | None = None
    citations: list[CitationResponse] = []


class ChatResponse(BaseModel):
    id: UUID
    title: str
    messages: list[MessageResponse]


def _citation(source: CitedSource) -> CitationResponse:
    return CitationResponse(
        chunk_id=source.chunk_id,
        document_title=source.document_title,
        source=source.source,
        quote=source.quote,
        kind=source.kind,
        section=source.section,
        context=source.context,
    )


def _message(record: MessageRecord) -> MessageResponse:
    answer = record.answer
    if answer is None:
        return MessageResponse(role=record.role, text=record.content)
    return MessageResponse(
        role=record.role,
        text=record.content,
        answered=answer.answered,
        confidence=answer.confidence.value,
        citations=[_citation(s) for s in answer.sources],
    )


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
    list_chats: ListChats | None = None,
    open_chat: OpenChat | None = None,
    delete_chat: DeleteChat | None = None,
    show_usage: ShowUsage | None = None,
    unavailable_errors: tuple[type[Exception], ...] = (),
) -> FastAPI:
    """`unavailable_errors` are the errors that mean a dependency (the database) cannot be
    reached; the composition root names them, so this adapter imports no driver. They are
    answered 503, which the app shows as "not reachable, try again", not as a crash."""

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await on_shutdown()

    app = FastAPI(title="AI Portfolio Assistant", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cors_allowed_origins),
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
        # The login cookie must travel with the frontend's requests.
        allow_credentials=True,
    )

    async def unavailable(_: Request, error: Exception) -> JSONResponse:
        _log.warning("dependency unreachable: %s", type(error).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Jotabot is not reachable right now. Please try again shortly."},
        )

    for error_type in unavailable_errors:
        app.add_exception_handler(error_type, unavailable)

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
        if list_chats is not None and open_chat is not None:
            _add_chat_routes(app, list_chats, open_chat, current_asker)
        if delete_chat is not None:
            _add_delete_chat_route(app, delete_chat, current_asker)
        if show_usage is not None:
            _add_usage_route(app, show_usage, current_asker)
    return app


def _add_usage_route(app: FastAPI, show_usage: ShowUsage, current_asker: CurrentAsker) -> None:
    @app.get("/api/usage", responses={401: {}})
    async def usage(asker: Annotated[Asker, Depends(current_asker)]) -> UsageResponse:
        """The person's own questions and spend today, against their limits."""
        used = await show_usage.execute(asker)
        return UsageResponse(
            questions_last_minute=used.questions_last_minute,
            questions_per_minute=used.questions_per_minute,
            questions_today=used.questions_today,
            questions_per_day=used.questions_per_day,
            spend_today_usd=float(used.spend_today_usd),
            daily_spend_limit_usd=float(used.daily_spend_limit_usd),
            resets_at=used.resets_at,
        )


def _add_delete_chat_route(
    app: FastAPI, delete_chat: DeleteChat, current_asker: CurrentAsker
) -> None:
    @app.delete("/api/chats/{chat_id}", status_code=204, responses={401: {}, 404: {}})
    async def delete(chat_id: UUID, asker: Annotated[Asker, Depends(current_asker)]) -> None:
        """Deletes one of the person's own chats: it is marked deleted and never shown again.
        The rows stay, so its usage stays counted."""
        try:
            await delete_chat.execute(asker, chat_id)
        except SessionNotFound:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found.") from None


def _add_chat_routes(
    app: FastAPI, list_chats: ListChats, open_chat: OpenChat, current_asker: CurrentAsker
) -> None:
    @app.get("/api/chats", responses={401: {}})
    async def chats(
        asker: Annotated[Asker, Depends(current_asker)],
    ) -> list[ChatSummaryResponse]:
        """The person's own chats, most recently active first."""
        return [
            ChatSummaryResponse(id=c.id, title=c.title, updated_at=c.updated_at)
            for c in await list_chats.execute(asker)
        ]

    @app.get("/api/chats/{chat_id}", responses={401: {}, 404: {}})
    async def chat(chat_id: UUID, asker: Annotated[Asker, Depends(current_asker)]) -> ChatResponse:
        """One of the person's chats with every message and the sources each answer showed."""
        try:
            opened = await open_chat.execute(asker, chat_id)
        except SessionNotFound:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found.") from None
        return ChatResponse(
            id=opened.id, title=opened.title, messages=[_message(m) for m in opened.messages]
        )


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
        # The name only: the context note never leaves the server.
        return MeResponse(name=audience.person, candidate=access.candidate)

    @app.get("/api/welcome")
    async def welcome() -> WelcomeResponse:
        """Whose portfolio this is and where to ask for access, for the login page."""
        return WelcomeResponse(candidate=access.candidate, contact_url=access.contact_url)

    @app.post("/api/login", responses={401: {}})
    async def log_in(body: LoginRequest, request: Request, response: Response) -> MeResponse:
        """Exchanges a login link token for a login session cookie. A device already signed in
        as the link's person keeps its session."""
        try:
            logged_in = await access.log_in.execute(body.token, request.cookies.get(SESSION_COOKIE))
        except InvalidLogin:
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "This login link is not valid. It may have expired.",
            ) from None
        return await start_session(logged_in, response)

    async def start_session(logged_in: LoggedIn, response: Response) -> MeResponse:
        if logged_in.session_token is None:  # already signed in on this device: keep it
            return await me_of(logged_in.asker)
        response.set_cookie(
            SESSION_COOKIE,
            logged_in.session_token,
            max_age=int(SESSION_LIFETIME.total_seconds()),
            httponly=True,  # page scripts cannot read it
            secure=access.secure_cookie,
            samesite="lax",  # other sites cannot make the browser send it with a POST
        )
        return await me_of(logged_in.asker)

    dev_log_in = access.dev_log_in
    if dev_log_in is not None:

        @app.post("/api/dev-login", responses={503: {}})
        async def dev_login(response: Response) -> MeResponse:
            """Local development only: signs in as the configured person, no link needed."""
            try:
                logged_in = await dev_log_in.execute()
            except UnknownUser:
                raise HTTPException(
                    status.HTTP_503_SERVICE_UNAVAILABLE,
                    "Dev login: no allowed user has DEV_LOGIN_EMAIL. Add one with the admin CLI.",
                ) from None
            return await start_session(logged_in, response)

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
            citations=[_citation(cite(c.chunk, c.quote)) for c in answer.citations],
        )
