"""Part 4: short by default, long only when asked."""

from fastapi.testclient import TestClient

from config import Settings
from length_policy import instruction, sentence_limit, shorten, wants_detail
from main import create_app


def test_a_plain_question_asks_for_a_short_answer():
    assert sentence_limit("चेनची फी किती आहे?") == 3
    assert "at most 3 short sentences" in instruction("चेनची फी किती आहे?")


def test_the_word_for_what_is_not_a_request_for_detail():
    """'काय' (what) contains 'का'; a two-letter word must not decide the budget."""
    assert wants_detail("काय आहे?") is False


def test_a_detail_question_gets_room():
    for question in ("हे सविस्तर सांगा", "explain step by step", "यह विस्तार से बताओ"):
        assert wants_detail(question) is True
        assert sentence_limit(question) > 3


def test_the_cut_happens_at_a_sentence_end():
    long = "एक. दोन. तीन. चार. पाच."

    assert shorten(long, 3) == "एक. दोन. तीन. …"


def test_a_short_answer_is_left_alone():
    assert shorten("एक. दोन.", 3) == "एक. दोन."


def test_a_question_mark_also_ends_a_sentence():
    assert shorten("काय? का? कधी? कुठे?", 3).endswith("…")


def test_the_prompt_asks_for_a_short_answer_and_does_not_cut_one(tmp_path):
    """The model is told to be brief; the answer itself is never chopped."""
    from local_provider import build_prompt

    assert "at most 3 short sentences" in build_prompt("काय आहे?", "mr")
    assert "Answer fully" in build_prompt("हे सविस्तर सांगा", "mr")

    class Chatty:
        name = "chatty"

        def generate(self, message, language, context=""):
            return "एक. दोन. तीन. चार. पाच."

    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Chatty(),
        )
    )

    body = client.post("/chat", json={"message": "काय आहे?", "language": "mr"}).json()

    assert body["reply"] == "एक. दोन. तीन. चार. पाच."


def test_shorten_requires_a_positive_integer_sentence_limit():
    import pytest

    for limit in (0, -1, True, 1.5, "3"):
        with pytest.raises(ValueError, match="positive integer"):
            shorten("एक. दोन.", limit)
