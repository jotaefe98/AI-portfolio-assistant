"""Grounded answers: the schema the model must follow, and the checks every answer passes.

The model never sees chunk IDs. Sources are numbered [1]..[n] in the prompt, and the model
cites those numbers; they are mapped back to the real chunks here. Short numbers cost fewer
tokens and cannot be mistyped into another valid ID.
"""

import json
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Any

from portfolio.domain.retrieval import RetrievedChunk

# The JSON schema the model's output must follow (structured output).
ANSWER_SCHEMA: MappingProxyType[str, Any] = MappingProxyType(
    {
        "type": "object",
        "properties": {
            "answered": {
                "type": "boolean",
                "description": "false when the sources do not contain the answer",
            },
            "conversational": {
                "type": "boolean",
                "description": "true for small talk or an off-topic redirect: no facts, no sources",
            },
            "answer": {
                "type": "string",
                "description": "the reply; its last sentence is a call to action (a question)",
            },
            "citations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "source": {"type": "integer", "description": "the source number"},
                        "quote": {
                            "type": "string",
                            "description": "a short exact quote from that source",
                        },
                    },
                    "required": ["source", "quote"],
                    "additionalProperties": False,
                },
            },
            "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        },
        "required": ["answered", "answer", "citations", "confidence"],
        "additionalProperties": False,
    }
)


# Long enough for a greeting plus a call to action; too short to smuggle in an uncited answer.
MAX_CONVERSATIONAL_CHARS = 600


class Confidence(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class InvalidAnswer(ValueError):
    """The model's output broke a rule; the message says which, so it can be repaired."""


@dataclass(frozen=True, slots=True)
class Citation:
    chunk: RetrievedChunk
    quote: str


@dataclass(frozen=True, slots=True)
class Answer:
    answered: bool  # False: the sources did not contain the answer, and it says so
    text: str
    citations: tuple[Citation, ...]
    confidence: Confidence


# Markdown emphasis and code marks. Sources are Markdown ("cost is **deterministic**") and a
# faithful quote often drops them, so they are ignored on both sides when matching.
_MARKDOWN_MARKS = re.compile(r"[*`]")


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", _MARKDOWN_MARKS.sub("", text)).strip().lower()


# A model sometimes adds or changes a word at the edge of an otherwise exact quote ("he
# owned..." for "and owned..."). Up to this many words may be dropped from each end, and
# what is left must still be most of the quote: it is kept only if it matches exactly.
MAX_EDGE_WORDS_DROPPED = 2
MIN_KEPT_SHARE = 0.75
MIN_KEPT_WORDS = 4


def exact_part(quote: str, source: str) -> str | None:
    """The quote, or its largest part that appears word for word in the source after at most
    a couple of stray words are dropped from its ends. None if no such part is most of it.
    Only words that are in the source are ever kept."""
    haystack = _normalise(source)
    if _normalise(quote) in haystack:
        return quote.strip()
    words = quote.split()
    shortest = max(MIN_KEPT_WORDS, math.ceil(len(words) * MIN_KEPT_SHARE))
    options = [
        (start, end)
        for start in range(MAX_EDGE_WORDS_DROPPED + 1)
        for end in range(MAX_EDGE_WORDS_DROPPED + 1)
        if (start or end) and len(words) - start - end >= shortest
    ]
    for start, end in sorted(options, key=lambda option: option[0] + option[1]):
        part = " ".join(words[start : len(words) - end])
        if _normalise(part) in haystack:
            return part
    return None


def parse_answer(
    raw: str, sources: Sequence[RetrievedChunk], private_notes: Sequence[str] = ()
) -> Answer:
    """Validates the model's JSON against every rule, or raises InvalidAnswer.

    - It follows the schema.
    - An answer that claims something cites at least one source. A conversational reply (small
      talk, or steering an off-topic request back) states no facts, so it needs none, and it
      is kept short so it cannot carry an uncited answer.
    - Each citation points to a source that was retrieved, and quotes it word for word.
    - Every link it contains appears in a retrieved source.
    - It does not repeat a private context note (they steer answers, never surface).
    """
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise InvalidAnswer(f"not valid JSON: {error.msg}") from None
    if not isinstance(data, dict):
        raise InvalidAnswer("the output must be a JSON object")

    answered = data.get("answered")
    conversational = data.get("conversational", False)
    text = data.get("answer")
    raw_citations = data.get("citations")
    try:
        confidence = Confidence(str(data.get("confidence")))
    except ValueError:
        raise InvalidAnswer("confidence must be low, medium or high") from None
    if not isinstance(answered, bool) or not isinstance(text, str) or not text.strip():
        raise InvalidAnswer("answered must be a boolean and answer a non-empty string")
    if not isinstance(conversational, bool):
        raise InvalidAnswer("conversational must be a boolean")
    if conversational and len(text) > MAX_CONVERSATIONAL_CHARS:
        raise InvalidAnswer(
            f"a conversational reply must be under {MAX_CONVERSATIONAL_CHARS} characters; "
            "an answer about the candidate needs citations"
        )
    if not isinstance(raw_citations, list):
        raise InvalidAnswer("citations must be a list")

    citations: list[Citation] = []
    for item in raw_citations:
        if not isinstance(item, dict):
            raise InvalidAnswer("each citation must be an object")
        number, quote = item.get("source"), item.get("quote")
        if not isinstance(number, int) or not 1 <= number <= len(sources):
            raise InvalidAnswer(f"citation source {number!r} is not one of 1..{len(sources)}")
        if not isinstance(quote, str) or not quote.strip():
            raise InvalidAnswer(f"the citation of source {number} has no quote")
        chunk = sources[number - 1]
        exact = exact_part(quote, chunk.content)
        if exact is None:
            raise InvalidAnswer(
                f"the quote for source {number} is not an exact quote from it: {quote!r}"
            )
        citations.append(Citation(chunk=chunk, quote=exact))

    if conversational:
        answered = True  # shown as a normal reply, not as "not in the documents"
    elif answered and not citations:
        raise InvalidAnswer("an answer must cite at least one source")

    for url in _URL.findall(text):
        url = url.rstrip(_URL_TRAILING)
        if not any(url in chunk.content for chunk in sources):
            raise InvalidAnswer(f"the link {url} is not in the sources; only share links they give")

    for note in private_notes:
        if _leaks(note, text):
            raise InvalidAnswer("the answer repeats private context; use it, never quote it")

    return Answer(answered, text.strip(), tuple(citations), confidence)


# Links in an answer must appear in a retrieved source, so the model cannot invent one.
_URL = re.compile(r"https?://\S+")
_URL_TRAILING = ".,;:!?)]}'\"\u00bb\u201d\u2019"  # punctuation that closes a sentence


# A note leaks if the answer repeats any run of this many consecutive words from it
# (punctuation and case ignored). Shorter notes leak if repeated whole.
_LEAK_WORDS = 6


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def _leaks(note: str, text: str) -> bool:
    note_words = _words(note)
    if not note_words:
        return False
    haystack = " ".join(_words(text))
    size = min(_LEAK_WORDS, len(note_words))
    return any(
        " ".join(note_words[i : i + size]) in haystack for i in range(len(note_words) - size + 1)
    )


def cannot_answer(reason: str) -> Answer:
    """The safe fallback when no valid grounded answer could be produced."""
    return Answer(answered=False, text=reason, citations=(), confidence=Confidence.LOW)
