"""Ports: what the application needs from the outside world. Adapters implement them."""

from typing import Protocol


class HealthProbe(Protocol):
    """Checks one dependency (a database, a model provider, ...)."""

    @property
    def name(self) -> str: ...

    async def is_healthy(self) -> bool:
        """Return False instead of raising when the dependency is down."""
        ...
