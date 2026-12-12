"""Readiness: is every component the app depends on working? Pure rules, no I/O."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ComponentCheck:
    name: str
    healthy: bool


@dataclass(frozen=True, slots=True)
class Readiness:
    checks: tuple[ComponentCheck, ...]

    @property
    def ready(self) -> bool:
        """Ready only when there is at least one check and all of them pass."""
        return bool(self.checks) and all(check.healthy for check in self.checks)
