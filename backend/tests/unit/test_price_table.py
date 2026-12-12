"""The configured models can always be metered."""

from pathlib import Path

from portfolio.adapters.outbound.llm.prices import PRICE_TABLE

ENV_EXAMPLE = Path(__file__).parents[3] / ".env.example"


def _example_value(name: str) -> str:
    for line in ENV_EXAMPLE.read_text().splitlines():
        if line.startswith(f"{name}="):
            return line.split("=", 1)[1].strip()
    raise AssertionError(f"{name} is missing from .env.example")


def test_the_example_models_have_a_price() -> None:
    for name in ("CHAT_MODEL", "EMBEDDING_MODEL"):
        PRICE_TABLE.price_of(_example_value(name))


def test_the_price_table_has_a_version() -> None:
    assert PRICE_TABLE.version
