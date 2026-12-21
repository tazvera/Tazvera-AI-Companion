"""Part 7: Marathi typed in Latin letters finds Devanagari facts."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from roman import normalise, to_devanagari_token


def test_the_common_words_are_read():
    assert to_devanagari_token("kon") == "कोण"
    assert to_devanagari_token("ahes") == "आहेस"
    assert to_devanagari_token("kiti") == "किती"


def test_an_unknown_word_is_left_alone():
    assert to_devanagari_token("blockchain") == "blockchain"


def test_a_sentence_keeps_its_punctuation():
    assert normalise("tu kon ahes?") == "तू कोण आहेस?"


def test_a_latin_question_finds_a_devanagari_fact():
    """The whole point: the words meet, so the fact is retrieved."""
    from memory import MemoryEntry
    from memory_retrieval import MemoryRetriever

    entry = MemoryEntry(
        id="1",
        category="fact",
        content="व्यवहाराची फी किती आहे हे चेनवर ठरते.",
        language="mr",
        created_at="2026-12-21T00:00:00+00:00",
    )

    found = MemoryRetriever().retrieve([entry], "transaction chi fee kiti aahe", limit=1)

    assert found, "a Latin-typed Marathi question found nothing"
    assert "फी" in found[0].content
