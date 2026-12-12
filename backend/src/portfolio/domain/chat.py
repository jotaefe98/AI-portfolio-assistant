"""Chat sessions: always owned by one tenant, never shared."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ChatSession:
    id: UUID
    tenant_id: UUID
    user_id: UUID
    created_at: datetime
