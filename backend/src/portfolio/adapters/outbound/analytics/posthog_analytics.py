"""PostHog adapter for the Analytics port.

The SDK queues events and sends them in batches from a background thread, so `capture`
returns at once. Events are grouped by tenant, which gives the per-tenant view (cost,
questions) in PostHog. Nothing personal is sent: ids only, no names, emails or text.
"""

import logging

from posthog import Posthog

from portfolio.domain.analytics import ProductEvent

log = logging.getLogger(__name__)

# Events for nobody in particular (shared content) still need an id in PostHog.
SYSTEM_ID = "system"


class PostHogAnalytics:
    def __init__(self, api_key: str, host: str) -> None:
        # No GeoIP: the server's location says nothing about the person.
        self._client = Posthog(api_key, host=host, disable_geoip=True)

    def capture(self, event: ProductEvent) -> None:
        try:
            self._client.capture(
                event.name,
                distinct_id=str(event.user_id) if event.user_id else SYSTEM_ID,
                properties={
                    **event.properties,
                    "tenant_id": str(event.tenant_id) if event.tenant_id else None,
                    # Only real people get a person profile in PostHog.
                    "$process_person_profile": event.user_id is not None,
                },
                groups={"tenant": str(event.tenant_id)} if event.tenant_id else None,
            )
        except Exception:
            log.exception("analytics_capture_failed", extra={"event": event.name})

    def close(self) -> None:
        """Sends what is still queued. Called on shutdown."""
        self._client.shutdown()
