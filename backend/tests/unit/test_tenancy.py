import dataclasses
from uuid import uuid4

import pytest

from portfolio.domain.documents import Document, DocumentKind
from portfolio.domain.tenancy import TenantScope

TENANT_A = TenantScope(tenant_id=uuid4())
TENANT_B = TenantScope(tenant_id=uuid4())


def _document(owner: TenantScope | None) -> Document:
    return Document(
        id=uuid4(),
        tenant_id=owner.tenant_id if owner else None,
        kind=DocumentKind.CAREER if owner is None else DocumentKind.JOB_AD,
        title="Example",
        source="example.md",
    )


def test_shared_documents_are_visible_to_every_tenant() -> None:
    shared = _document(owner=None)
    assert shared.is_shared
    assert shared.is_visible_to(TENANT_A) and shared.is_visible_to(TENANT_B)


def test_a_tenant_document_is_visible_only_to_its_tenant() -> None:
    owned_by_a = _document(owner=TENANT_A)
    assert not owned_by_a.is_shared
    assert owned_by_a.is_visible_to(TENANT_A)
    assert not owned_by_a.is_visible_to(TENANT_B)


def test_a_scope_cannot_be_changed_once_created() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        TENANT_A.tenant_id = uuid4()  # type: ignore[misc]
