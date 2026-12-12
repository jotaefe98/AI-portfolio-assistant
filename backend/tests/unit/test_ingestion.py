import pytest

from portfolio.domain.documents import DocumentKind
from portfolio.domain.ingestion import (
    InvalidSourceDocument,
    SourceDocument,
    chunk_document,
    parse_source,
)

SOURCE = """---
kind: project
title: Route planner
---
# Route planner

A delivery route planner for a fictional courier.

## Stack

FastAPI and PostgreSQL.

## Results

### Cost

Fuel cost fell by a tenth.
"""


def _document(body: str) -> SourceDocument:
    return SourceDocument(kind=DocumentKind.CAREER, title="Career", source="career.md", body=body)


def test_parses_the_header_and_body() -> None:
    document = parse_source(SOURCE, "route-planner.md")
    assert document.kind is DocumentKind.PROJECT
    assert document.title == "Route planner"
    assert document.source == "route-planner.md"
    assert document.body.startswith("# Route planner")


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("no header", "must start"),
        ("---\nkind: project\ntitle: X\n", "not closed"),
        ("---\nkind: poem\ntitle: X\n---\nbody", "'kind' must be one of"),
        ("---\nkind: project\n---\nbody", "'title' is required"),
        ("---\nkind: project\ntitle: X\n---\n", "no content"),
        ("---\njust words\n---\nbody", "without ':'"),
    ],
)
def test_rejects_malformed_sources_with_a_clear_message(text: str, problem: str) -> None:
    with pytest.raises(InvalidSourceDocument, match=problem):
        parse_source(text, "bad.md")


def test_one_chunk_per_section_with_its_heading_path() -> None:
    chunks = chunk_document(parse_source(SOURCE, "route-planner.md"))
    assert [c.content.split("\n\n")[0] for c in chunks] == [
        "Route planner",
        "Route planner > Stack",
        "Route planner > Results > Cost",
    ]
    assert [c.index for c in chunks] == [0, 1, 2]
    assert chunks[2].content.endswith("Fuel cost fell by a tenth.")


def test_long_sections_split_at_paragraphs_within_the_limit() -> None:
    paragraphs = [f"Paragraph {i}. " + "word " * 40 for i in range(10)]
    chunks = chunk_document(_document("\n\n".join(paragraphs)), max_chars=500)
    assert len(chunks) > 1
    assert all(len(c.content) <= 500 for c in chunks)
    # Nothing is lost, and every chunk still carries the title.
    assert all(c.content.startswith("Career\n\n") for c in chunks)
    assert sum(c.content.count("Paragraph") for c in chunks) == 10


def test_an_overlong_paragraph_is_split_too() -> None:
    chunks = chunk_document(_document("x" * 2_000), max_chars=500)
    assert all(len(c.content) <= 500 for c in chunks)
    assert sum(c.content.count("x") for c in chunks) == 2_000


def test_the_content_hash_changes_with_the_content() -> None:
    document = parse_source(SOURCE, "route-planner.md")
    same = parse_source(SOURCE, "route-planner.md")
    edited = parse_source(SOURCE.replace("a tenth", "a fifth"), "route-planner.md")
    assert document.content_hash == same.content_hash
    assert document.content_hash != edited.content_hash
