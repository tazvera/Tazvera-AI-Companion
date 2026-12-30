"""Tests for optional local semantic memory retrieval.

Write-first: these tests define the contract before the implementation is used.
No network, no model download, no real embedding weights required in CI.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

import pytest
from fastapi.testclient import TestClient

from config import Settings, load_settings
from memory import MemoryEntry
from memory_retrieval import MemoryRetriever


def _entry(
    id_: str,
    content: str,
    *,
    language: str = "en",
    created_at: str = "2026-01-01T00:00:00+00:00",
    category: str = "general",
) -> MemoryEntry:
    return MemoryEntry(
        id=id_,
        category=category,
        content=content,
        language=language,
        created_at=created_at,
    )


class FakeEmbeddingProvider:
    """Deterministic vectors keyed by exact text for unit tests."""

    def __init__(self, table: dict[str, list[float]]) -> None:
        self.table = table
        self.calls: list[list[str]] = []

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        out: list[list[float]] = []
        for text in texts:
            if text not in self.table:
                raise KeyError(f"no fake vector for {text!r}")
            out.append(list(self.table[text]))
        return out


class PassthroughEmbeddingProvider:
    """Returns one unique unit vector per distinct string (order-stable)."""

    def __init__(self, dim: int = 4) -> None:
        self.dim = dim
        self._seen: dict[str, list[float]] = {}

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            if text not in self._seen:
                idx = len(self._seen) % self.dim
                vec = [0.0] * self.dim
                vec[idx] = 1.0
                self._seen[text] = vec
            vectors.append(list(self._seen[text]))
        return vectors


# --- ranking -----------------------------------------------------------------


def test_semantic_ranks_matching_memory_above_unrelated():
    from semantic_memory import SemanticMemoryRetriever

    # Query close to memory A, orthogonal to memory B.
    provider = FakeEmbeddingProvider(
        {
            "What is my favourite drink?": [1.0, 0.0, 0.0],
            "I like masala chai in the morning": [0.95, 0.05, 0.0],
            "My bike is red": [0.0, 1.0, 0.0],
        }
    )
    retriever = SemanticMemoryRetriever(provider, threshold=0.3)
    results = retriever.retrieve(
        [
            _entry("bike", "My bike is red"),
            _entry("chai", "I like masala chai in the morning"),
        ],
        "What is my favourite drink?",
        limit=5,
    )
    assert [e.id for e in results] == ["chai"]


def test_marathi_and_hindi_passed_unchanged_to_provider():
    from semantic_memory import SemanticMemoryRetriever

    mr = "मला दुपारच्या जेवणात वरण भात आवडते"
    hi = "मुझे सुबह चाय पसंद है"
    en_q = "What food do I like?"
    provider = FakeEmbeddingProvider(
        {
            en_q: [1.0, 0.0],
            mr: [0.9, 0.1],
            hi: [0.2, 0.9],
        }
    )
    retriever = SemanticMemoryRetriever(provider, threshold=0.2)
    retriever.retrieve(
        [_entry("mr1", mr, language="mr"), _entry("hi1", hi, language="hi")],
        en_q,
        limit=2,
    )
    # First call embeds query + memory contents; strings must be exact.
    flat = [t for batch in provider.calls for t in batch]
    assert mr in flat
    assert hi in flat
    assert en_q in flat


def test_similarity_threshold_filters_unrelated():
    from semantic_memory import SemanticMemoryRetriever

    provider = FakeEmbeddingProvider(
        {
            "pets": [1.0, 0.0],
            "I have a cat": [0.99, 0.01],
            "I work in Pune": [0.1, 0.99],
        }
    )
    retriever = SemanticMemoryRetriever(provider, threshold=0.5)
    results = retriever.retrieve(
        [_entry("a", "I have a cat"), _entry("b", "I work in Pune")],
        "pets",
        limit=5,
    )
    assert [e.id for e in results] == ["a"]


def test_tie_break_by_newest_then_id():
    from semantic_memory import SemanticMemoryRetriever

    # Identical vectors -> same score; newer created_at wins, then id.
    provider = FakeEmbeddingProvider(
        {
            "q": [1.0, 0.0],
            "same A": [1.0, 0.0],
            "same B": [1.0, 0.0],
        }
    )
    retriever = SemanticMemoryRetriever(provider, threshold=0.1)
    results = retriever.retrieve(
        [
            _entry("b", "same B", created_at="2026-01-01T00:00:00+00:00"),
            _entry("a", "same A", created_at="2026-06-01T00:00:00+00:00"),
        ],
        "q",
        limit=2,
    )
    assert [e.id for e in results] == ["a", "b"]


def test_empty_query_returns_empty():
    from semantic_memory import SemanticMemoryRetriever

    provider = FakeEmbeddingProvider({"x": [1.0]})
    retriever = SemanticMemoryRetriever(provider, threshold=0.1)
    assert retriever.retrieve([_entry("1", "x")], "   ", limit=5) == []


def test_empty_memory_list_returns_empty():
    from semantic_memory import SemanticMemoryRetriever

    provider = FakeEmbeddingProvider({"q": [1.0]})
    retriever = SemanticMemoryRetriever(provider, threshold=0.1)
    assert retriever.retrieve([], "q", limit=5) == []


def test_non_positive_limit_returns_empty():
    from semantic_memory import SemanticMemoryRetriever

    provider = FakeEmbeddingProvider({"q": [1.0], "m": [1.0]})
    retriever = SemanticMemoryRetriever(provider, threshold=0.1)
    assert retriever.retrieve([_entry("1", "m")], "q", limit=0) == []
    assert retriever.retrieve([_entry("1", "m")], "q", limit=-1) == []


# --- vector validation -------------------------------------------------------


def test_wrong_vector_count_raises():
    from semantic_memory import EmbeddingError, SemanticMemoryRetriever

    class BadCount:
        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            return [[1.0, 0.0]]  # always one vector

    with pytest.raises(EmbeddingError):
        SemanticMemoryRetriever(BadCount(), threshold=0.1).retrieve(
            [_entry("1", "a"), _entry("2", "b")], "q", limit=2
        )


def test_inconsistent_dimensions_raise():
    from semantic_memory import EmbeddingError, SemanticMemoryRetriever

    class BadDim:
        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            return [[1.0, 0.0] if i == 0 else [1.0, 0.0, 0.0] for i in range(len(texts))]

    with pytest.raises(EmbeddingError):
        SemanticMemoryRetriever(BadDim(), threshold=0.1).retrieve(
            [_entry("1", "a")], "q", limit=1
        )


def test_nan_inf_and_zero_vectors_fail_safely():
    from semantic_memory import EmbeddingError, SemanticMemoryRetriever

    class BadValues:
        def __init__(self, vec):
            self.vec = vec

        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            return [list(self.vec) for _ in texts]

    for bad in ([float("nan"), 0.0], [float("inf"), 0.0], [0.0, 0.0]):
        with pytest.raises(EmbeddingError):
            SemanticMemoryRetriever(BadValues(bad), threshold=0.1).retrieve(
                [_entry("1", "a")], "q", limit=1
            )


# --- local model path / offline ---------------------------------------------


def test_missing_model_path_rejected_without_network(tmp_path: Path):
    from semantic_memory import LocalModelNotAvailableError, LocalSentenceTransformerProvider

    missing = tmp_path / "no-such-model"
    with pytest.raises(LocalModelNotAvailableError):
        LocalSentenceTransformerProvider(str(missing))


def test_model_path_must_be_directory(tmp_path: Path):
    from semantic_memory import LocalModelNotAvailableError, LocalSentenceTransformerProvider

    file_path = tmp_path / "not-a-dir.txt"
    file_path.write_text("x", encoding="utf-8")
    with pytest.raises(LocalModelNotAvailableError):
        LocalSentenceTransformerProvider(str(file_path))


def test_local_loader_uses_offline_only_flags(monkeypatch, tmp_path: Path):
    from semantic_memory import LocalSentenceTransformerProvider

    model_dir = tmp_path / "model"
    model_dir.mkdir()
    captured: dict = {}

    class FakeST:
        def __init__(self, path, **kwargs):
            captured["path"] = path
            captured["kwargs"] = kwargs

        def encode(self, texts, **kwargs):
            return [[1.0, 0.0] for _ in texts]

    import semantic_memory as sm

    monkeypatch.setattr(sm, "_import_sentence_transformer", lambda: FakeST)
    provider = LocalSentenceTransformerProvider(str(model_dir))
    vectors = provider.embed(["hello"])
    assert len(vectors) == 1
    assert captured["path"] == str(model_dir)
    assert captured["kwargs"].get("local_files_only") is True
    assert captured["kwargs"].get("trust_remote_code") is False
    assert str(captured["kwargs"].get("device", "cpu")).startswith("cpu")


# --- hybrid / fallback / config ---------------------------------------------


def test_feature_disabled_uses_lexical_only():
    from semantic_memory import build_memory_retriever

    lexical = MemoryRetriever()
    # Semantic would rank differently; disabled must ignore provider.
    class AlwaysFail:
        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            raise RuntimeError("should not be called")

    retriever = build_memory_retriever(
        semantic_enabled=False,
        embedding_provider=AlwaysFail(),
        lexical=lexical,
        threshold=0.1,
    )
    entries = [
        _entry("1", "I like masala chai"),
        _entry("2", "red bicycle in the shed"),
    ]
    # Lexical: query shares "chai"
    results = retriever.retrieve(entries, "chai please", limit=5)
    assert [e.id for e in results] == ["1"]


def test_missing_provider_falls_back_to_lexical():
    from semantic_memory import build_memory_retriever

    retriever = build_memory_retriever(
        semantic_enabled=True,
        embedding_provider=None,
        lexical=MemoryRetriever(),
        threshold=0.1,
    )
    entries = [_entry("1", "masala chai every morning")]
    results = retriever.retrieve(entries, "chai", limit=3)
    assert [e.id for e in results] == ["1"]


def test_semantic_failure_falls_back_to_lexical():
    from semantic_memory import build_memory_retriever

    class Boom:
        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            raise RuntimeError("embed failed")

    retriever = build_memory_retriever(
        semantic_enabled=True,
        embedding_provider=Boom(),
        lexical=MemoryRetriever(),
        threshold=0.1,
    )
    entries = [_entry("1", "masala chai every morning")]
    results = retriever.retrieve(entries, "chai", limit=3)
    assert [e.id for e in results] == ["1"]


def test_settings_semantic_defaults_off():
    settings = load_settings({})
    assert settings.memory_semantic_enabled is False
    assert settings.memory_embedding_model_path == ""
    assert settings.memory_semantic_threshold > 0


def test_chat_still_works_when_semantic_enabled_without_model():
    """Enabled flag + missing model must not break /chat (lexical fallback)."""
    from main import create_app
    from brain import NullProvider
    from cryptography.fernet import Fernet

    key = Fernet.generate_key().decode()
    settings = Settings(
        memory_enabled=True,
        memory_encryption_key=key,
        memory_semantic_enabled=True,
        memory_embedding_model_path="/nonexistent/model/path",
        ai_provider="none",
    )
    client = TestClient(create_app(settings, provider=NullProvider()))
    response = client.post(
        "/chat",
        json={"message": "hello there", "language": "en"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "reply" in body


def test_consent_still_required_for_save(tmp_path: Path):
    from memory import EncryptedMemoryStore, PrivacyConsentError
    from cryptography.fernet import Fernet

    key = Fernet.generate_key().decode()
    store = EncryptedMemoryStore(str(tmp_path / "m.db"), key)
    with pytest.raises(PrivacyConsentError):
        store.save_memory("secret", user_consent=False)


def test_malformed_provider_vectors_raise_embedding_error_not_type_error():
    from semantic_memory import EmbeddingError, _validate_vectors

    for vectors in ([None], ["not-a-vector"], [["not-a-number"]], [[1.0], [None]]):
        with pytest.raises(EmbeddingError):
            _validate_vectors(vectors, len(vectors))
