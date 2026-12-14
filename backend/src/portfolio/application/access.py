"""Use cases: issue login links (admin), log in, recognise a session, log out."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from types import MappingProxyType

from portfolio.application.ports import AccessAdmin, Analytics, LoginSessions, NoAnalytics
from portfolio.domain.access import (
    LOGIN_LINK_LIFETIME,
    SESSION_LIFETIME,
    InvalidLogin,
    hash_token,
    new_token,
)
from portfolio.domain.analytics import LOGGED_IN, ProductEvent
from portfolio.domain.tenancy import Asker

Now = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


class UnknownUser(Exception):
    """No allowed user has this email."""


@dataclass(frozen=True, slots=True)
class LoginLink:
    token: str  # goes in the link Juan sends; shown once, never stored
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class LoggedIn:
    asker: Asker
    # Goes in the cookie; never stored. None when the device was already signed in as this
    # person: its cookie stays as it is.
    session_token: str | None
    expires_at: datetime


class IssueLoginLink:
    def __init__(self, admin: AccessAdmin, now: Now = utc_now) -> None:
        self._admin = admin
        self._now = now

    async def execute(self, email: str) -> LoginLink:
        user_id = await self._admin.find_user(email)
        if user_id is None:
            raise UnknownUser(email)
        token = new_token()
        expires_at = self._now() + LOGIN_LINK_LIFETIME
        await self._admin.add_login_link(user_id, hash_token(token), expires_at)
        return LoginLink(token=token, expires_at=expires_at)


class LogIn:
    def __init__(
        self, sessions: LoginSessions, now: Now = utc_now, analytics: Analytics | None = None
    ) -> None:
        self._sessions = sessions
        self._now = now
        self._analytics = analytics or NoAnalytics()

    async def execute(self, link_token: str, current_session: str | None = None) -> LoggedIn:
        """Signs in with a login link. `current_session` is the device's own session token,
        if any: when it already belongs to the link's person, it is kept rather than a new one
        opened (people often open the same link again)."""
        session_token = new_token()
        expires_at = self._now() + SESSION_LIFETIME
        redeemed = await self._sessions.redeem(
            hash_token(link_token),
            hash_token(session_token),
            expires_at,
            hash_token(current_session) if current_session else None,
        )
        if redeemed is None:
            raise InvalidLogin
        asker = redeemed.asker
        self._analytics.capture(
            ProductEvent(
                LOGGED_IN,
                asker.user_id,
                asker.scope.tenant_id,
                MappingProxyType({"new_device": redeemed.new_session}),
            )
        )
        return LoggedIn(
            asker=redeemed.asker,
            session_token=session_token if redeemed.new_session else None,
            expires_at=expires_at,
        )


class DevLogIn:
    """Local development only: signs in as one fixed person, as if they had opened a fresh
    login link. It goes through the same link and session path as a real login."""

    def __init__(self, issue: IssueLoginLink, log_in: LogIn, email: str) -> None:
        self._issue = issue
        self._log_in = log_in
        self._email = email

    async def execute(self) -> LoggedIn:
        link = await self._issue.execute(self._email)
        return await self._log_in.execute(link.token)


class Authenticate:
    def __init__(self, sessions: LoginSessions) -> None:
        self._sessions = sessions

    async def execute(self, session_token: str | None) -> Asker | None:
        if not session_token:
            return None
        return await self._sessions.resolve(hash_token(session_token))


class LogOut:
    def __init__(self, sessions: LoginSessions) -> None:
        self._sessions = sessions

    async def execute(self, session_token: str) -> None:
        await self._sessions.end(hash_token(session_token))
