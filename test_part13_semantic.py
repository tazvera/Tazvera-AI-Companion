"""Semantic memory: the mode, and the truth about whether it is ready."""

from fastapi.testclient import TestClient

from config import Settings, load_settings
from main import create_app


def client(tmp_path, **overrides):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False, **overrides))
    )


def test_the_default_mode_is_hybrid():
    assert Settings().memory_semantic_mode == "hybrid"


def test_an_unknown_mode_falls_back_to_hybrid(monkeypatch):
    monkeypatch.setenv("MEMORY_SEMANTIC_MODE", "magic")

    assert load_settings().memory_semantic_mode == "hybrid"


def test_the_mode_is_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("MEMORY_SEMANTIC_MODE", "lexical")

    assert load_settings().memory_semantic_mode == "lexical"


def test_capabilities_say_it_is_not_ready_without_a_model(tmp_path):
    body = client(tmp_path).get("/capabilities").json()

    block = body["semantic_memory"]
    assert block["enabled"] is False
    assert block["mode"] == "hybrid"
    assert block["ready"] is False
    assert block["model_path"] is None


def test_capabilities_say_not_ready_when_the_path_is_missing(tmp_path):
    body = client(
        tmp_path,
        memory_semantic_enabled=True,
        memory_embedding_model_path=str(tmp_path / "nowhere"),
    ).get("/capabilities").json()

    block = body["semantic_memory"]
    assert block["enabled"] is True
    assert block["model_present"] is False
    assert block["ready"] is False


class FakeLexical:
    def __init__(self):
        self.calls = 0

    def retrieve(self, entries, query, limit=5):
        self.calls += 1
        return list(entries)[:limit]


class BrokenSemantic:
    def __init__(self):
        self.calls = 0

    def retrieve(self, entries, query, limit=5):
        self.calls += 1
        raise RuntimeError("no embeddings")


def test_lexical_mode_never_touches_the_vectors():
    from memory import MemoryEntry
    from semantic_memory import FallbackMemoryRetriever

    lexical, semantic = FakeLexical(), BrokenSemantic()
    retriever = FallbackMemoryRetriever(
        lexical=lexical, semantic=semantic, semantic_enabled=True, mode="lexical"
    )
    entry = MemoryEntry(id="1", category="fact", content="काहीतरी", language="mr", created_at="2026-12-21T00:00:00+00:00")

    found = retriever.retrieve([entry], "काहीतरी")

    assert found == [entry]
    assert semantic.calls == 0


def test_semantic_mode_does_not_quietly_use_words_instead():
    from memory import MemoryEntry
    from semantic_memory import FallbackMemoryRetriever

    lexical, semantic = FakeLexical(), BrokenSemantic()
    retriever = FallbackMemoryRetriever(
        lexical=lexical, semantic=semantic, semantic_enabled=True, mode="semantic"
    )
    entry = MemoryEntry(id="1", category="fact", content="काहीतरी", language="mr", created_at="2026-12-21T00:00:00+00:00")

    assert retriever.retrieve([entry], "काहीतरी") == []
    assert lexical.calls == 0
