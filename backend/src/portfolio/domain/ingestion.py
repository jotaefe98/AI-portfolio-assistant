"""Turning a Markdown source document into chunks that retrieval can search and cite.

A source file starts with a small header, then Markdown:

    ---
    kind: project
    title: Route planner
    ---
    # Route planner
    ...

Chunks follow the document's own structure: one per section (a heading and its text),
and a long section is split at paragraph boundaries. Every chunk starts with the document
title and its heading path, so it still makes sense on its own when retrieved.
"""

import hashlib
import re
from dataclasses import dataclass

from portfolio.domain.documents import DocumentKind

# Long enough for a coherent passage, short enough to cite precisely. In characters, not
# tokens: simple, provider-independent, and roughly 300 tokens of English text.
MAX_CHUNK_CHARS = 1_200

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


class InvalidSourceDocument(ValueError):
    """The file does not follow the expected format; the message says what is wrong."""


@dataclass(frozen=True, slots=True)
class SourceDocument:
    kind: DocumentKind
    title: str
    source: str  # where it came from, e.g. its file name; unique per tenant
    body: str

    @property
    def content_hash(self) -> str:
        """Changes whenever anything that would change the chunks changes."""
        material = "\n".join((self.kind.value, self.title, self.body))
        return hashlib.sha256(material.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class Chunk:
    index: int
    content: str


def parse_source(text: str, source: str) -> SourceDocument:
    """Reads the header (`kind`, `title`) and the Markdown body of a source file."""
    lines = text.strip().splitlines()
    if not lines or lines[0].strip() != "---":
        raise InvalidSourceDocument(f"{source}: must start with a '---' header")
    try:
        end = next(i for i, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration:
        raise InvalidSourceDocument(f"{source}: the header is not closed with '---'") from None

    header: dict[str, str] = {}
    for line in lines[1:end]:
        key, separator, value = line.partition(":")
        if not separator:
            raise InvalidSourceDocument(f"{source}: header line without ':': {line!r}")
        header[key.strip().lower()] = value.strip()

    try:
        kind = DocumentKind(header.get("kind", ""))
    except ValueError:
        allowed = ", ".join(k.value for k in DocumentKind)
        raise InvalidSourceDocument(f"{source}: 'kind' must be one of: {allowed}") from None
    title = header.get("title", "")
    if not title:
        raise InvalidSourceDocument(f"{source}: 'title' is required")
    body = "\n".join(lines[end + 1 :]).strip()
    if not body:
        raise InvalidSourceDocument(f"{source}: the document has no content")
    return SourceDocument(kind=kind, title=title, source=source, body=body)


def chunk_document(document: SourceDocument, max_chars: int = MAX_CHUNK_CHARS) -> list[Chunk]:
    pieces: list[str] = []
    for path, text in _sections(document.body):
        prefix = " > ".join([document.title, *path]) + "\n\n"
        for part in _split(text, max_chars - len(prefix)):
            pieces.append(prefix + part)
    return [Chunk(index=i, content=content) for i, content in enumerate(pieces)]


def _sections(body: str) -> list[tuple[list[str], str]]:
    """(heading path, text) for each section that has text. The top heading usually
    repeats the title, so it is left out of the path."""
    sections: list[tuple[list[str], str]] = []
    path: list[tuple[int, str]] = []
    buffer: list[str] = []

    def flush() -> None:
        text = "\n".join(buffer).strip()
        if text:
            sections.append(([title for level, title in path if level > 1], text))
        buffer.clear()

    for line in body.splitlines():
        match = _HEADING.match(line)
        if match:
            flush()
            level = len(match.group(1))
            path = [(lv, title) for lv, title in path if lv < level]
            path.append((level, match.group(2)))
        else:
            buffer.append(line)
    flush()
    return sections


def _split(text: str, max_chars: int) -> list[str]:
    """Packs paragraphs into parts of at most max_chars; an overlong paragraph is split
    at sentence ends, and as a last resort at the limit itself."""
    parts: list[str] = []
    current = ""
    for unit in _units(text, max_chars):
        candidate = f"{current}\n\n{unit}" if current else unit
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                parts.append(current)
            current = unit
    if current:
        parts.append(current)
    return parts


def _units(text: str, max_chars: int) -> list[str]:
    units: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) <= max_chars:
            units.append(paragraph)
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            while len(sentence) > max_chars:
                units.append(sentence[:max_chars])
                sentence = sentence[max_chars:]
            if sentence:
                units.append(sentence)
    return units


@dataclass(frozen=True, slots=True)
class ChunkParts:
    """A chunk read back: the section it comes from (its heading path, without the document
    title) and its text, without the prefix that `chunk_document` added."""

    section: str
    text: str


def chunk_parts(content: str) -> ChunkParts:
    first, _, rest = content.partition("\n\n")
    if not rest:
        return ChunkParts(section="", text=content.strip())
    _title, _, path = first.partition(" > ")
    return ChunkParts(section=path.strip(), text=rest.strip())
