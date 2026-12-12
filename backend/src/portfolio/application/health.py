"""Use case: check that every dependency is reachable."""

import asyncio
from collections.abc import Sequence

from portfolio.application.ports import HealthProbe
from portfolio.domain.health import ComponentCheck, Readiness


class CheckReadiness:
    def __init__(self, probes: Sequence[HealthProbe]) -> None:
        self._probes = tuple(probes)

    async def execute(self) -> Readiness:
        results = await asyncio.gather(
            *(probe.is_healthy() for probe in self._probes), return_exceptions=True
        )
        # A probe that raises counts as unhealthy, even though the port asks it not to.
        checks = tuple(
            ComponentCheck(name=probe.name, healthy=result is True)
            for probe, result in zip(self._probes, results, strict=True)
        )
        return Readiness(checks=checks)
