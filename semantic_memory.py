"""Optional local semantic memory retrieval for Tazvera AI Companion.

Ranks already-decrypted, user-approved memories by cosine similarity of
local embeddings. This module never:

- downloads a model;
- calls a remote embedding API;
- persists embeddings or plaintext copies;
- replaces the lexical retriever in ``memory_retrieval.py``.

Semantic mode is off by default. When enabled without a usable local model or
provider, callers must fall back to lexical retrieval.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol, Sequence

from memory import MemoryEntry
from memory_retrieval import MemoryRetriever


class EmbeddingError(ValueError):
    """Raised when embedding vectors are missing, malformed, or unusable."""


class LocalModelNotAvailableError(RuntimeError):
    """Raised when a configured local model path cannot be used offline."""


class EmbeddingProvider(Protocol):
    """Minimal seam so tests can inject deterministic vectors."""

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Return one dense vector per input text, same order and length."""


def _created_at_key(value: str) -> float:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.timestamp()
    except (TypeError, ValueError, OverflowError):
        return float("-inf")


def _validate_vectors(
    vectors: list[list[float]], expected_count: int
) -> list[list[float]]:
    try:
        actual_count = len(vectors)
    except (TypeError, OverflowError):
        raise EmbeddingError("Embedding provider returned an invalid vector collection.") from None
    if actual_count != expected_count:
        raise EmbeddingError(
            f"Expected {expected_count} embedding vectors, got {actual_count}."
        )
    if expected_count == 0:
        return []

    cleaned: list[list[float]] = []
    dimension: int | None = None
    for index, vector in enumerate(vectors):
        if isinstance(vector, (str, bytes, bytearray)):
            raise EmbeddingError(f"Embedding at index {index} is not a numeric vector.")
        try:
            components = [float(component) for component in vector]
        except (TypeError, ValueError, OverflowError):
            raise EmbeddingError(f"Embedding at index {index} contains invalid values.") from None
        if dimension is None:
            dimension = len(components)
            if dimension <= 0:
                raise EmbeddingError("Embedding vectors must have positive dimension.")
        elif len(components) != dimension:
            raise EmbeddingError(
                f"Embedding dimension mismatch at index {index}: "
                f"expected {dimension}, got {len(components)}."
            )
        if any(not math.isfinite(component) for component in components):
            raise EmbeddingError(
                f"Embedding at index {index} contains NaN or infinity."
            )
        norm = math.sqrt(sum(component * component for component in components))
        if norm == 0.0:
            raise EmbeddingError(f"Embedding at index {index} has zero norm.")
        cleaned.append([component / norm for component in components])
    return cleaned

def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    """Cosine similarity for two already L2-normalised vectors."""
    return sum(a * b for a, b in zip(left, right))


@dataclass
class SemanticMemoryRetriever:
    """Rank memories by local embedding similarity only."""

    provider: EmbeddingProvider
    threshold: float = 0.35

    def retrieve(
        self,
        entries: Sequence[MemoryEntry],
        query: str,
        limit: int = 5,
    ) -> list[MemoryEntry]:
        if limit <= 0:
            return []
        if not entries:
            return []
        if not (query or "").strip():
            return []

        unique: list[MemoryEntry] = []
        seen: set[str] = set()
        for entry in entries:
            if entry.id in seen:
                continue
            seen.add(entry.id)
            unique.append(entry)

        texts = [query] + [entry.content for entry in unique]
        raw = self.provider.embed(texts)
        vectors = _validate_vectors(list(raw), len(texts))
        query_vec = vectors[0]
        memory_vecs = vectors[1:]

        ranked: list[tuple[float, float, str, MemoryEntry]] = []
        for entry, vector in zip(unique, memory_vecs):
            score = cosine_similarity(query_vec, vector)
            if score < self.threshold:
                continue
            ranked.append(
                (score, _created_at_key(entry.created_at), entry.id, entry)
            )

        ranked.sort(key=lambda item: (-item[0], -item[1], item[2]))
        return [item[3] for item in ranked[:limit]]


def _import_sentence_transformer():
    """Import hook isolated for tests (offline loader injection)."""
    from sentence_transformers import SentenceTransformer  # type: ignore

    return SentenceTransformer


class LocalSentenceTransformerProvider:
    """Load a sentence-transformers model only from an existing local directory.

    Never downloads. CPU by default. Requires the optional dependency
    ``sentence-transformers`` (see requirements-semantic.txt).
    """

    def __init__(self, model_path: str, device: str = "cpu") -> None:
        path = Path(model_path)
        if not path.exists() or not path.is_dir():
            raise LocalModelNotAvailableError(
                f"MEMORY_EMBEDDING_MODEL_PATH is not an existing directory: "
                f"{model_path!r}"
            )
        st_cls = _import_sentence_transformer()
        self._model = st_cls(
            str(path),
            device=device,
            local_files_only=True,
            trust_remote_code=False,
        )

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        encoded = self._model.encode(
            list(texts),
            convert_to_numpy=True,
            normalize_embeddings=False,
            show_progress_bar=False,
        )
        return [list(map(float, row)) for row in encoded]


@dataclass
class FallbackMemoryRetriever:
    """Use semantic ranking when possible; otherwise lexical retrieval."""

    lexical: MemoryRetriever
    semantic: SemanticMemoryRetriever | None
    semantic_enabled: bool
    mode: str = "hybrid"

    def retrieve(
        self,
        entries: Sequence[MemoryEntry],
        query: str,
        limit: int = 5,
    ) -> list[MemoryEntry]:
        # The mode is obeyed, not merely reported: "lexical" never embeds,
        # "semantic" never falls back to words, "hybrid" tries vectors first.
        if self.mode == "lexical":
            return self.lexical.retrieve(entries, query, limit=limit)

        if (
            self.semantic_enabled
            and self.semantic is not None
        ):
            try:
                return self.semantic.retrieve(entries, query, limit=limit)
            except (EmbeddingError, LocalModelNotAvailableError, RuntimeError, OSError):
                # Soft fallback: never take /chat down because embeddings failed.
                if self.mode == "semantic":
                    return []
        return self.lexical.retrieve(entries, query, limit=limit)


def build_memory_retriever(
    *,
    semantic_enabled: bool,
    embedding_provider: EmbeddingProvider | None,
    lexical: MemoryRetriever | None = None,
    threshold: float = 0.35,
    mode: str = "hybrid",
) -> FallbackMemoryRetriever:
    """Assemble the retriever used by /chat.

    Semantic ranking is used only when explicitly enabled and a provider is
    available. Otherwise the lexical retriever is used unchanged.
    """
    lexical_retriever = lexical if lexical is not None else MemoryRetriever()
    semantic = None
    if semantic_enabled and embedding_provider is not None:
        semantic = SemanticMemoryRetriever(
            provider=embedding_provider,
            threshold=threshold,
        )
    return FallbackMemoryRetriever(
        lexical=lexical_retriever,
        semantic=semantic,
        semantic_enabled=semantic_enabled,
        mode=mode,
    )


def try_build_local_embedding_provider(
    model_path: str,
) -> EmbeddingProvider | None:
    """Return a local provider, or None if path/dependency is unavailable."""
    if not (model_path or "").strip():
        return None
    try:
        return LocalSentenceTransformerProvider(model_path.strip())
    except (LocalModelNotAvailableError, ImportError, OSError, ValueError, RuntimeError):
        return None
