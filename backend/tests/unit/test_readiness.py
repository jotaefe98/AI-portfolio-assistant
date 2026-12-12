import pytest

from portfolio.application.health import CheckReadiness
from portfolio.domain.health import ComponentCheck, Readiness
from tests.fakes import FakeProbe

pytestmark = pytest.mark.anyio


def test_not_ready_without_checks() -> None:
    assert Readiness(checks=()).ready is False


def test_not_ready_when_any_check_fails() -> None:
    checks = (ComponentCheck("database", True), ComponentCheck("llm", False))
    assert Readiness(checks=checks).ready is False


async def test_ready_when_all_probes_are_healthy() -> None:
    readiness = await CheckReadiness([FakeProbe("database"), FakeProbe("llm")]).execute()
    assert readiness.ready is True
    assert [c.name for c in readiness.checks] == ["database", "llm"]


async def test_unhealthy_probe_makes_it_not_ready() -> None:
    readiness = await CheckReadiness([FakeProbe("database", healthy=False)]).execute()
    assert readiness.ready is False


async def test_probe_that_raises_counts_as_unhealthy() -> None:
    readiness = await CheckReadiness([FakeProbe("database", raises=True)]).execute()
    assert readiness.checks == (ComponentCheck("database", False),)
