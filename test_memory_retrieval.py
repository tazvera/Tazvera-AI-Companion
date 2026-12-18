"""Relevance, not recency: only memories that share words with the question."""

from memory import MemoryEntry
from memory_retrieval import MemoryRetriever


def entry(memory_id: str, content: str, created_at: str = "2026-12-01T10:00:00+00:00") -> MemoryEntry:
    return MemoryEntry(
        id=memory_id,
        category="conversation",
        content=content,
        language="mr",
        created_at=created_at,
    )


def test_a_matching_memory_is_returned():
    retriever = MemoryRetriever()
    hits = retriever.retrieve([entry("1", "मला मराठी आवडते")], "मराठी बद्दल सांग")

    assert [h.id for h in hits] == ["1"]


def test_an_unrelated_memory_is_not_a_fallback():
    retriever = MemoryRetriever()
    hits = retriever.retrieve([entry("1", "मला मराठी आवडते")], "आज हवामान कसं आहे?")

    assert hits == []


def test_a_blank_question_returns_nothing():
    retriever = MemoryRetriever()

    assert retriever.retrieve([entry("1", "काहीतरी")], "") == []
    assert retriever.retrieve([entry("1", "काहीतरी")], "आहे आणि मध्ये") == []


def test_hindi_words_match_hindi_memories():
    retriever = MemoryRetriever()
    hits = retriever.retrieve([entry("1", "मुझे हिंदी पसंद है")], "हिंदी के बारे में बताओ")

    assert [h.id for h in hits] == ["1"]


def test_the_limit_is_respected():
    retriever = MemoryRetriever()
    entries = [entry(str(i), f"मराठी नोंद क्रमांक {i}") for i in range(10)]

    assert len(retriever.retrieve(entries, "मराठी नोंद", limit=3)) == 3


def test_the_newer_memory_wins_a_tie():
    retriever = MemoryRetriever()
    older = entry("old", "मराठी नोंद", created_at="2026-01-01T10:00:00+00:00")
    newer = entry("new", "मराठी नोंद", created_at="2026-12-01T10:00:00+00:00")

    assert retriever.retrieve([older, newer], "मराठी नोंद")[0].id == "new"


def test_duplicate_ids_come_back_once():
    retriever = MemoryRetriever()
    same = entry("1", "मराठी नोदं")

    assert len(retriever.retrieve([same, same], "मराठी")) == 1


def test_the_input_list_is_not_mutated():
    retriever = MemoryRetriever()
    entries = [entry("1", "मराठी नोंद"), entry("2", "हिंदी नोंद")]
    before = [e.id for e in entries]

    retriever.retrieve(entries, "मराठी")

    assert [e.id for e in entries] == before


def test_a_zero_limit_returns_nothing():
    assert MemoryRetriever().retrieve([entry("1", "मराठी")], "मराठी", limit=0) == []
