"""Source documents: shared with every tenant, or owned by one."""

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from portfolio.domain.tenancy import TenantScope


class DocumentKind(StrEnum):
    CAREER = "career"
    PROJECT = "project"
    JOB_AD = "job_ad"
    COMPANY = "company"


@dataclass(frozen=True, slots=True)
class Document:
    id: UUID
    # None: shared with every tenant (career, projects). Set: owned by that tenant.
    tenant_id: UUID | None
    kind: DocumentKind
    title: str
    source: str

    @property
    def is_shared(self) -> bool:
        return self.tenant_id is None

    def is_visible_to(self, scope: TenantScope) -> bool:
        """The read rule: shared content, plus the tenant's own."""
        return self.is_shared or self.tenant_id == scope.tenant_id
