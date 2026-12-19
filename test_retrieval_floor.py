"""A weak match is worse than no match, so the weak tail is cut."""

from memory import MemoryEntry
from memory_retrieval import MemoryRetriever


def entry(id_: str, content: str) -> MemoryEntry:
    return MemoryEntry(
        id=id_,
        category="general",
        content=content,
        language="mr",
        created_at="2026-01-01T00:00:00+00:00",
    )


ENTRIES = [
    entry("1", "मला मराठी आवडते"),
    entry("2", "आज पाऊस पडला होता"),
    entry("3", "माझं नाव दत्तू आहे"),
    entry("4", "मला चहा आवडतो"),
]


def test_the_best_match_always_survives():
    hits = MemoryRetriever().retrieve(ENTRIES, "माझं नाव काय आहे?", limit=5)

    assert [h.id for h in hits] == ["3"]


def test_a_shared_word_still_finds_its_memory():
    hits = MemoryRetriever().retrieve(ENTRIES, "चहा", limit=5)

    assert [h.id for h in hits] == ["4"]


def test_the_weak_tail_is_dropped():
    """Two memories share a word; only the stronger one is worth the context."""
    entries = [
        entry("a", "पुणे महाराष्ट्रात आहे आणि तिथे पाऊस पडतो"),
        entry("b", "पाऊस"),
        entry("c", "माझं नाव दत्तू आहे"),
    ]

    hits = MemoryRetriever().retrieve(entries, "पुण्यात पाऊस पडतो का?", limit=5)

    assert hits, "something has to come back"
    assert hits[0].id == "a", "the fuller match wins"
    assert "c" not in [h.id for h in hits], "an unrelated memory is not context"


def test_nothing_is_returned_when_nothing_matches():
    assert MemoryRetriever().retrieve(ENTRIES, "दोन आणि तीन किती?") == []


def test_a_blank_query_returns_nothing():
    assert MemoryRetriever().retrieve(ENTRIES, "   ") == []
