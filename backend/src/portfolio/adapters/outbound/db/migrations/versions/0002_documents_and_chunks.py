"""Source documents and their searchable chunks: shared, or owned by one tenant.

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE documents (
            id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            -- NULL: shared with every tenant (career, projects). Set: owned by one tenant.
            tenant_id  uuid REFERENCES tenants (id) ON DELETE CASCADE,
            kind       text NOT NULL CHECK (kind IN ('career', 'project', 'job_ad', 'company')),
            title      text NOT NULL,
            -- Where it came from (e.g. a file name), so ingesting it again updates it.
            source     text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            -- NULLS NOT DISTINCT: two shared documents can't have the same source either.
            UNIQUE NULLS NOT DISTINCT (tenant_id, source)
        )
    """)

    op.execute("""
        CREATE TABLE document_chunks (
            id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            document_id   uuid NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
            -- Copied from the document (see the trigger below), so retrieval can filter
            -- by tenant without a join.
            tenant_id     uuid,
            chunk_index   integer NOT NULL CHECK (chunk_index >= 0),
            content       text NOT NULL,
            -- Semantic search: the embedding of the content (768 dimensions).
            embedding     vector(768) NOT NULL,
            -- Keyword search: kept in sync by Postgres, with English word stemming.
            search_vector tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
            UNIQUE (document_id, chunk_index)
        )
    """)
    # HNSW: approximate nearest-neighbour index for cosine similarity.
    op.execute("""
        CREATE INDEX document_chunks_embedding_idx ON document_chunks
            USING hnsw (embedding vector_cosine_ops)
    """)
    op.execute("""
        CREATE INDEX document_chunks_search_vector_idx ON document_chunks
            USING gin (search_vector)
    """)

    # A chunk's tenant always comes from its document, whatever the insert says. Otherwise
    # a chunk of a tenant-owned document could be stored as shared and leak to everyone.
    op.execute("""
        CREATE FUNCTION document_chunks_inherit_tenant() RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            NEW.tenant_id := (SELECT tenant_id FROM documents WHERE id = NEW.document_id);
            RETURN NEW;
        END
        $$
    """)
    op.execute("""
        CREATE TRIGGER document_chunks_inherit_tenant
            BEFORE INSERT OR UPDATE OF document_id, tenant_id ON document_chunks
            FOR EACH ROW EXECUTE FUNCTION document_chunks_inherit_tenant()
    """)

    # Row-Level Security: the API's role reads shared content plus its own tenant's, and
    # writes nothing. Ingestion runs in the admin CLI, which connects as the table owner.
    for table in ("documents", "document_chunks"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"""
            CREATE POLICY tenant_reads_shared_and_own ON {table}
                FOR SELECT USING (tenant_id IS NULL OR tenant_id = app_current_tenant())
        """)


def downgrade() -> None:
    op.execute("DROP TABLE document_chunks")
    op.execute("DROP FUNCTION document_chunks_inherit_tenant()")
    op.execute("DROP TABLE documents")
