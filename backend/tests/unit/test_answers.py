import json
from uuid import uuid4

import pytest

from portfolio.domain.answers import (
    Confidence,
    InvalidAnswer,
    cannot_answer,
    exact_part,
    parse_answer,
)
from portfolio.domain.prompting import (
    LANGUAGE_REMINDER,
    Audience,
    Turn,
    build_messages,
    follow_up_context,
    repair_messages,
)
from portfolio.domain.retrieval import RetrievedChunk

SOURCES = [
    RetrievedChunk(uuid4(), uuid4(), "Career", "career.md", "Sam cut p95 latency to 180 ms."),
    RetrievedChunk(uuid4(), uuid4(), "Project", "p.md", "Driving distance fell by 14 percent."),
]
AUDIENCE = Audience(
    person="Alex",
    person_note=(
        "Product manager reviewing the application, wants the big picture. Her team values"
        " reliability and cost visibility above all."
    ),
)


def _raw(**overrides: object) -> str:
    data: dict[str, object] = {
        "answered": True,
        "answer": "Sam brought p95 latency down to 180 ms.",
        "citations": [{"source": 1, "quote": "p95 latency to 180 ms"}],
        "confidence": "high",
    }
    data.update(overrides)
    return json.dumps(data)


def test_a_valid_answer_maps_citations_back_to_chunks() -> None:
    answer = parse_answer(_raw(), SOURCES)
    assert answer.answered and answer.confidence is Confidence.HIGH
    [citation] = answer.citations
    assert citation.chunk == SOURCES[0]


def test_quotes_are_matched_ignoring_markdown_bold_and_code_marks() -> None:
    source = RetrievedChunk(
        uuid4(), uuid4(), "ADR", "adr.md", "Cost is **deterministic**: tokens times a `price`."
    )
    raw = _raw(
        answer="Cost is computed from tokens.",
        citations=[{"source": 1, "quote": "Cost is deterministic: tokens times a price."}],
    )
    assert parse_answer(raw, [source]).citations[0].chunk == source


_ARDESSA = (
    "He built the Salesforce integration end to end, and owned the HubSpot Marketplace "
    "submission and the Salesforce AppExchange security review."
)


def test_a_stray_word_at_the_edge_of_a_quote_is_dropped_and_the_exact_part_kept() -> None:
    changed = "he owned the HubSpot Marketplace launch and the Salesforce AppExchange review."
    assert exact_part(changed, _ARDESSA) is None  # "launch": a changed word in the middle
    quote = "he owned the HubSpot Marketplace submission and the Salesforce AppExchange security"
    assert exact_part(quote, _ARDESSA) == (
        "owned the HubSpot Marketplace submission and the Salesforce AppExchange security"
    )
    source = RetrievedChunk(uuid4(), uuid4(), "Ardessa", "ardessa.md", _ARDESSA)
    raw = _raw(
        answer="He owned the marketplace submissions.",
        citations=[{"source": 1, "quote": "he owned the HubSpot Marketplace submission and"}],
    )
    assert parse_answer(raw, [source]).citations[0].quote == (
        "owned the HubSpot Marketplace submission and"
    )


def test_a_quote_is_refused_when_too_little_of_it_is_exact() -> None:
    assert exact_part("he owned the HubSpot", _ARDESSA) is None  # 3 of 4 words left
    assert exact_part("Juan led the HubSpot Marketplace submission", _ARDESSA) is None
    assert exact_part("owned the HubSpot launch and the review", _ARDESSA) is None


def test_quotes_are_matched_ignoring_case_and_spacing() -> None:
    raw = _raw(citations=[{"source": 2, "quote": "driving   DISTANCE fell"}])
    assert parse_answer(raw, SOURCES).citations[0].chunk == SOURCES[1]


@pytest.mark.parametrize(
    ("raw", "problem"),
    [
        ("not json", "not valid JSON"),
        ("[]", "JSON object"),
        (_raw(confidence="sure"), "confidence"),
        (_raw(answer=""), "non-empty"),
        (_raw(citations=[]), "at least one source"),
        (_raw(citations=[{"source": 3, "quote": "x"}]), "not one of 1..2"),
        (_raw(citations=[{"source": 1, "quote": "latency of 90 ms"}]), "not an exact quote"),
        (_raw(citations=[{"source": 1, "quote": " "}]), "no quote"),
    ],
)
def test_answers_that_break_a_rule_are_rejected(raw: str, problem: str) -> None:
    with pytest.raises(InvalidAnswer, match=problem):
        parse_answer(raw, SOURCES)


def test_saying_it_does_not_know_needs_no_citation() -> None:
    raw = _raw(answered=False, answer="I do not have that information.", citations=[])
    answer = parse_answer(raw, SOURCES)
    assert not answer.answered and answer.citations == ()


LINK_SOURCES = [
    RetrievedChunk(
        uuid4(), uuid4(), "Project", "p.md", "WordHoard is live at https://wordhoard.example.test/."
    )
]


def test_a_link_from_the_sources_is_kept() -> None:
    raw = _raw(
        answer="Try WordHoard at https://wordhoard.example.test/.",
        citations=[{"source": 1, "quote": "WordHoard is live"}],
    )
    assert "https://wordhoard.example.test/" in parse_answer(raw, LINK_SOURCES).text


def test_a_link_that_is_not_in_the_sources_is_rejected() -> None:
    raw = _raw(
        answer="Try WordHoard at https://wordhoard.example.test/ or https://made-up.example.test.",
        citations=[{"source": 1, "quote": "WordHoard is live"}],
    )
    with pytest.raises(InvalidAnswer, match=r"made-up\.example\.test"):
        parse_answer(raw, LINK_SOURCES)


def test_small_talk_needs_no_citation_and_shows_as_a_normal_reply() -> None:
    raw = _raw(
        answered=False,
        conversational=True,
        answer="Hi Alex! Happy to help. Would you like an overview of Sam's career?",
        citations=[],
    )
    answer = parse_answer(raw, SOURCES)
    assert answer.answered and answer.citations == ()


def test_a_long_conversational_reply_is_rejected_so_it_cannot_carry_an_uncited_answer() -> None:
    raw = _raw(conversational=True, answer="Sam did a lot. " * 60, citations=[])
    with pytest.raises(InvalidAnswer, match="conversational"):
        parse_answer(raw, SOURCES)


def test_conversational_must_be_a_boolean() -> None:
    with pytest.raises(InvalidAnswer, match="conversational"):
        parse_answer(_raw(conversational="yes"), SOURCES)


def test_the_prompt_names_who_is_asking_and_keeps_the_assistant_on_topic() -> None:
    [system, _] = build_messages("Sam Example", AUDIENCE, SOURCES, [], "Q?")
    assert "You are talking with Alex, who" in system.content
    assert "This assistant itself" in system.content
    assert "call to action" in system.content
    assert "never write source numbers" in system.content
    assert "use the audience note" in system.content


@pytest.mark.parametrize(
    "leak",
    [
        "Sure: values reliability and cost visibility above all, that is the note.",
        "My notes say: Product manager reviewing the application, wants the big picture.",
        "They VALUE reliability, and cost-visibility... above all!".replace("VALUE", "values"),
    ],
)
def test_an_answer_that_repeats_a_private_note_is_rejected(leak: str) -> None:
    with pytest.raises(InvalidAnswer, match="private context"):
        parse_answer(_raw(answer=leak), SOURCES, AUDIENCE.private_notes)


def test_using_a_note_without_repeating_it_is_fine() -> None:
    answer = parse_answer(
        _raw(answer="Sam made the API reliable: p95 latency to 180 ms."),
        SOURCES,
        AUDIENCE.private_notes,
    )
    assert answer.answered


def test_the_notes_go_in_the_system_message_and_the_question_stays_user_input() -> None:
    messages = build_messages(
        "Sam Example", AUDIENCE, SOURCES, [Turn("user", "hi"), Turn("assistant", "hello")], "Q?"
    )
    system, *conversation = messages
    assert system.role == "system"
    assert AUDIENCE.person_note in system.content
    assert "Example Co" not in system.content
    assert "[1] Career" in system.content and "[2] Project" in system.content
    assert [(m.role, m.content) for m in conversation] == [
        ("user", "hi"),
        ("assistant", "hello"),
        ("user", f"Q?{LANGUAGE_REMINDER}"),
    ]
    assert all(AUDIENCE.person_note not in m.content for m in conversation)


def test_without_sources_the_prompt_says_so() -> None:
    [system, _] = build_messages("Sam Example", AUDIENCE, [], [], "Q?")
    assert "(none found)" in system.content


def test_a_repair_shows_the_rejected_output_and_the_reason() -> None:
    messages = build_messages("Sam Example", AUDIENCE, SOURCES, [], "Q?")
    repaired = repair_messages(messages, "bad output", "not valid JSON")
    assert repaired[-2].content == "bad output"
    assert "not valid JSON" in repaired[-1].content
    assert "character for character" in repaired[-1].content


def test_the_fallback_cites_nothing() -> None:
    fallback = cannot_answer("Sorry.")
    assert not fallback.answered and fallback.citations == ()


def test_a_short_follow_up_is_searched_with_the_previous_exchange() -> None:
    history = [
        Turn("user", "Tell me about Velada predictions."),
        Turn("assistant", "Sam built a prediction game. Want to hear about its stack?"),
    ]
    text = follow_up_context("yes please", history)
    assert text is not None
    assert "Velada predictions" in text and "its stack" in text and text.endswith("yes please")


def test_a_full_question_is_searched_on_its_own() -> None:
    history = [Turn("user", "Tell me about Velada."), Turn("assistant", "A prediction game.")]
    question = "What did Sam do at the consultancy before the startup?"
    assert follow_up_context(question, history) is None
    assert follow_up_context("yes please", []) is None
