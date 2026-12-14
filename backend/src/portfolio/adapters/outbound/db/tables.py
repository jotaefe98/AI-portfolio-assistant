"""The schema as SQLAlchemy Core tables, for building queries in Python.

The migrations are the source of truth; these definitions mirror them. A drift test
compares the two, so they cannot silently disagree. Policies, triggers and functions live
only in the migrations: they are not something queries need to know about.
"""

from pgvector.sqlalchemy import VECTOR
from sqlalchemy import (
    Column,
    Computed,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    MetaData,
    Numeric,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID

EMBEDDING_DIMENSIONS = 768

metadata = MetaData()


def _id() -> Column[object]:
    return Column("id", UUID(as_uuid=True), primary_key=True, server_default=func.gen_random_uuid())


def _created_at() -> Column[object]:
    return Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now())


tenants = Table(
    "tenants",
    metadata,
    _id(),
    Column("name", Text, nullable=False, unique=True),
    Column("context_note", Text, nullable=False, server_default=""),
    Column("status", Text, nullable=False, server_default="active"),
    _created_at(),
)

allowed_users = Table(
    "allowed_users",
    metadata,
    _id(),
    Column(
        "tenant_id",
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("email", Text, nullable=False),
    Column("display_name", Text, nullable=False),
    Column("context_note", Text, nullable=False, server_default=""),
    Column("expires_at", DateTime(timezone=True)),
    _created_at(),
    UniqueConstraint("id", "tenant_id", name="allowed_users_id_tenant_key"),
    Index("allowed_users_email_key", func.lower("email"), unique=True),
    Index("allowed_users_tenant_id_idx", "tenant_id"),
)

documents = Table(
    "documents",
    metadata,
    _id(),
    # NULL: shared with every tenant. Set: owned by that tenant.
    Column("tenant_id", UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE")),
    Column("kind", Text, nullable=False),
    Column("title", Text, nullable=False),
    Column("source", Text, nullable=False),
    Column("content_hash", Text, nullable=False),
    _created_at(),
    UniqueConstraint("tenant_id", "source", postgresql_nulls_not_distinct=True),
)

document_chunks = Table(
    "document_chunks",
    metadata,
    _id(),
    Column(
        "document_id",
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    ),
    # Always the document's tenant: a database trigger sets it.
    Column("tenant_id", UUID(as_uuid=True)),
    Column("chunk_index", Integer, nullable=False),
    Column("content", Text, nullable=False),
    Column("embedding", VECTOR(EMBEDDING_DIMENSIONS), nullable=False),
    Column(
        "search_vector",
        TSVECTOR,
        Computed("to_tsvector('english'::regconfig, content)", persisted=True),
    ),
    UniqueConstraint("document_id", "chunk_index"),
    Index(
        "document_chunks_embedding_idx",
        "embedding",
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    ),
    Index("document_chunks_search_vector_idx", "search_vector", postgresql_using="gin"),
)

chat_sessions = Table(
    "chat_sessions",
    metadata,
    _id(),
    Column(
        "tenant_id",
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("user_id", UUID(as_uuid=True), nullable=False),
    _created_at(),
    # Set when the person deletes the chat; the rows stay (see migration 0008).
    Column("deleted_at", DateTime(timezone=True)),
    ForeignKeyConstraint(
        ["user_id", "tenant_id"],
        ["allowed_users.id", "allowed_users.tenant_id"],
        ondelete="CASCADE",
    ),
    UniqueConstraint("id", "tenant_id"),
    Index("chat_sessions_user_id_idx", "user_id", "created_at"),
)

chat_messages = Table(
    "chat_messages",
    metadata,
    _id(),
    Column("session_id", UUID(as_uuid=True), nullable=False),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("role", Text, nullable=False),
    Column("content", Text, nullable=False),
    # Assistant messages only: answered, confidence and the cited sources (a snapshot).
    Column("answer", JSONB),
    _created_at(),
    ForeignKeyConstraint(
        ["session_id", "tenant_id"],
        ["chat_sessions.id", "chat_sessions.tenant_id"],
        ondelete="CASCADE",
    ),
    Index("chat_messages_session_id_idx", "session_id", "created_at"),
)

llm_usage_logs = Table(
    "llm_usage_logs",
    metadata,
    _id(),
    # No foreign key on purpose: the cost history outlives a deleted tenant.
    Column("tenant_id", UUID(as_uuid=True)),
    Column("user_id", UUID(as_uuid=True), ForeignKey("allowed_users.id", ondelete="SET NULL")),
    Column("session_id", UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="SET NULL")),
    Column("operation", Text, nullable=False),
    Column("model", Text, nullable=False),
    Column("prompt_tokens", Integer, nullable=False, server_default="0"),
    Column("completion_tokens", Integer, nullable=False, server_default="0"),
    Column("latency_ms", Integer, nullable=False),
    Column("cost_usd", Numeric(12, 8), nullable=False),
    Column("price_version", Text, nullable=False),
    Column("status", Text, nullable=False),
    Column("error", Text),
    _created_at(),
    Index("llm_usage_logs_tenant_idx", "tenant_id", "created_at"),
    Index("llm_usage_logs_user_idx", "user_id", "created_at"),
    Index("llm_usage_logs_created_at_idx", "created_at"),
)

login_tokens = Table(
    "login_tokens",
    metadata,
    _id(),
    Column(
        "user_id",
        UUID(as_uuid=True),
        ForeignKey("allowed_users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("token_hash", Text, nullable=False, unique=True),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("used_at", DateTime(timezone=True)),  # last time it signed a device in
    Column("uses", Integer, nullable=False, server_default="0"),  # devices it signed in
    _created_at(),
    Index("login_tokens_user_id_idx", "user_id"),
)

auth_sessions = Table(
    "auth_sessions",
    metadata,
    _id(),
    Column(
        "user_id",
        UUID(as_uuid=True),
        ForeignKey("allowed_users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("token_hash", Text, nullable=False, unique=True),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("ended_at", DateTime(timezone=True)),
    _created_at(),
    Index("auth_sessions_user_id_idx", "user_id"),
)
