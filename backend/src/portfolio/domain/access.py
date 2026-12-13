"""Access: login links and login sessions.

Tokens are random secrets given to a person (in a link, then in a cookie). Only their
SHA-256 hashes are stored, so reading the database is not enough to log in.
"""

import hashlib
import secrets
from datetime import timedelta

# How long a login link stays valid. Juan sends links himself, so allow for a slow inbox.
# Until then it signs in any number of devices (say a computer first, then a phone).
LOGIN_LINK_LIFETIME = timedelta(days=7)
# How long a login session lasts. A user's own access expiry still ends it earlier.
SESSION_LIFETIME = timedelta(days=30)


class InvalidLogin(Exception):
    """The login link is unknown, expired, or its user has no access. One error for
    all of them, so a caller learns nothing about which."""


def new_token() -> str:
    """256 random bits, URL-safe."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
