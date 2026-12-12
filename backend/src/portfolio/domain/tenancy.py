"""Tenancy: every read or write happens on behalf of exactly one tenant (company)."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class TenantScope:
    """The tenant a request acts for, taken from the logged-in user, never from the request.

    Every repository method requires one, and there is no "all tenants" scope, so a query
    that forgets the tenant cannot be written: it does not type-check.
    """

    tenant_id: UUID


class UserNotInTenant(Exception):
    """The user does not exist, or belongs to another tenant: the two look the same."""


@dataclass(frozen=True, slots=True)
class Asker:
    """The logged-in user and their tenant. Comes from the login session, never from the
    request body."""

    scope: TenantScope
    user_id: UUID
