"""The price table: USD per million tokens, for every model the app may call.

Update it when a provider changes prices, or when a model is added, and bump the version:
every usage-log row records the version its cost was computed with. The gateway refuses to
start with a model that has no price here.

Paid-tier list prices, even while development runs on a free tier, so logged costs and
spend limits show what the bill would be.
"""

from decimal import Decimal
from types import MappingProxyType

from portfolio.domain.model_usage import ModelPrice, PriceTable

PRICE_TABLE = PriceTable(
    # Source: the provider's public pricing page, checked on this date.
    version="2026-12-12",
    prices=MappingProxyType(
        {
            "gemini/gemini-3.1-flash-lite": ModelPrice(
                input_per_million=Decimal("0.25"),
                output_per_million=Decimal("1.50"),  # thinking tokens are billed as output
            ),
            "gemini/gemini-embedding-001": ModelPrice(input_per_million=Decimal("0.15")),
        }
    ),
)
