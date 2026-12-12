"""Use case: ingest one source document: chunk it, embed the chunks, store them."""

from dataclasses import dataclass
from enum import StrEnum

from portfolio.application.model_gateway import ModelGateway
from portfolio.application.ports import DocumentWriter
from portfolio.domain.ingestion import SourceDocument, chunk_document
from portfolio.domain.model_usage import CallContext, EmbeddingPurpose
from portfolio.domain.tenancy import TenantScope

# Texts sent per embedding request; providers cap the batch size.
EMBEDDING_BATCH_SIZE = 50


class IngestOutcome(StrEnum):
    CREATED = "created"
    UPDATED = "updated"
    UNCHANGED = "unchanged"  # same content as last time: nothing embedded, nothing paid


@dataclass(frozen=True, slots=True)
class IngestResult:
    source: str
    outcome: IngestOutcome
    chunks: int


class IngestDocument:
    def __init__(self, gateway: ModelGateway, writer: DocumentWriter) -> None:
        self._gateway = gateway
        self._writer = writer

    async def execute(self, document: SourceDocument, owner: TenantScope | None) -> IngestResult:
        """`owner` None stores the document as shared with every tenant."""
        stored_hash = await self._writer.stored_hash(owner, document.source)
        if stored_hash == document.content_hash:
            return IngestResult(document.source, IngestOutcome.UNCHANGED, chunks=0)

        chunks = chunk_document(document)
        # Embedding costs are attributed to the owner tenant, or to no tenant if shared.
        context = CallContext(tenant_id=owner.tenant_id if owner else None)
        vectors: list[tuple[float, ...]] = []
        for start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
            batch = chunks[start : start + EMBEDDING_BATCH_SIZE]
            embeddings = await self._gateway.embed(
                context, tuple(chunk.content for chunk in batch), EmbeddingPurpose.DOCUMENT
            )
            vectors.extend(embeddings.vectors)

        await self._writer.replace(owner, document, list(zip(chunks, vectors, strict=True)))
        outcome = IngestOutcome.CREATED if stored_hash is None else IngestOutcome.UPDATED
        return IngestResult(document.source, outcome, chunks=len(chunks))
