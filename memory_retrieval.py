"""Deterministic lexical retrieval for user-approved Tazvera memories.

This is deliberately not called semantic/vector search. It ranks encrypted-store
records after decryption using Unicode-aware token overlap, inverse document
frequency, and an exact normalized-phrase bonus. It has no network dependency.
"""

from __future__ import annotations

import math
import re

from roman import to_devanagari_token
from datetime import datetime, timezone
from typing import Iterable

from memory import MemoryEntry

# Devanagari vowel signs are combining marks, and Python's \w does not match
# them, so a regex like [^\W_]+ chops "हिंदी" into "ह" and "द". Splitting on
# whitespace and trimming punctuation keeps the word whole in any script.
_EDGE = " \t\r\n.,;:!?\"'()[]{}<>|/\\…“”‘’।॥·-–—"

# Small, conservative stop-word set. Keep meaningful short words such as "मी"
# out of the index, but retain names, places, numbers, and domain terms.
_STOP_WORDS = frozenset(
    """
    a an the is are am i me my mine you your yours we our they them their
    what where when why how and or but to of in on at for with from about
    please tell explain can could would should do does did this that these those
    आहे आहेत होता होती होते मी माझा माझी माझे माझं मला तू तुझा तुझी तुझे
    तुम्ही तुमचा तुमची तुमचे काय कसे कसं आणि मध्ये वर ला चा ची चे एक ते तो ती
    हे ही हा की का नाही पण कर करा करतो म्हणजे कुठे कधी किती
    है हैं था थी थे मैं मेरा मेरी मेरे मुझे आप आपका आपकी आपके क्या कहाँ कब
    क्यों और में पर को से का की के यह वह नहीं लेकिन एक है
    """.split()
)


def _tokens(value: str) -> list[str]:
    tokens = []
    for raw in (value or "").split():
        token = raw.strip(_EDGE).casefold()
        if len(token) > 1 and token not in _STOP_WORDS:
            tokens.append(token)
    return tokens


def _normalized_phrase(value: str) -> str:
    return " ".join(
        raw.strip(_EDGE).casefold()
        for raw in (value or "").split()
        if raw.strip(_EDGE)
    )


def _created_at_key(value: str) -> float:
    """Return a sortable UTC timestamp; malformed dates sort as oldest."""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.timestamp()
    except (TypeError, ValueError, OverflowError):
        return float("-inf")


# An absolute floor of zero means "any shared word counts", which was the old
# behaviour. The real cut is relative: an entry that scores less than half of the
# best entry is noise next to it, and a small model will answer the noise.
DEFAULT_MIN_SCORE = 0.0
RELATIVE_FLOOR = 0.5


# Endings that are glued on in Marathi and Hindi. Longest first, so "च्यात"
# is removed before "चा" gets a chance to leave a stump behind.
SUFFIXES = (
    "्यांनी", "्यांना", "्यांचा", "्यांची", "्यांचे", "्यात", "्याने",
    "ांनी", "ांना", "ांचा", "ांची", "ांचे", "ांमध्ये", "ांसाठी", "ांत",
    "च्यात", "च्यां", "च्या", "ची", "चे", "चा",
    "साठी", "मध्ये", "तून", "कडे", "वर", "ला", "ने", "ते", "तो", "ती", "ात", "ेत",
    "ों", "ें", "े", "ी", "ा", "ं",
)
# Vowel signs left at the end of a stem, which carry no meaning on their own.
MATRAS = "ािीुूृेैोौंः"

MIN_STEM = 3


def _stem(token: str) -> str:
    """The part of a word that carries the meaning, endings removed."""
    word = token.strip()
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= MIN_STEM:
            word = word[: -len(suffix)]
            break
    return word.rstrip(MATRAS)


def _matches(token: str, document_tokens: set[str]) -> bool:
    """Exact match, the same stem, or the same stem with another ending.

    Marathi and Hindi glue endings onto words, and the stem itself can change:
    "पाणी" becomes "पाण्यात", "रुपया" becomes "रुपये". Comparing raw prefixes
    misses both, and the fact that would have answered the question is never
    retrieved.
    """
    if token in document_tokens:
        return True

    stem = _stem(token)
    if len(stem) < MIN_STEM:
        return False

    for candidate in document_tokens:
        if candidate == token:
            return True
        candidate_stem = _stem(candidate)
        if len(candidate_stem) < MIN_STEM:
            continue
        if stem == candidate_stem:
            return True
        # A longer word built on the same stem: "काम" and "कामाचे".
        if candidate_stem.startswith(stem) or stem.startswith(candidate_stem):
            if min(len(stem), len(candidate_stem)) >= 4:
                return True
    return False


class MemoryRetriever:
    """Rank memories against the current question without external services."""

    def retrieve(
        self,
        entries: Iterable[MemoryEntry],
        query: str,
        limit: int = 5,
        min_score: float = DEFAULT_MIN_SCORE,
    ) -> list[MemoryEntry]:
        """Return only memories with lexical evidence for the query.

        Ranking is deterministic: relevance first, then newest timestamp, then
        stable memory id. Duplicate ids are ignored. A blank/stop-word-only
        query intentionally returns no memories rather than dumping recent data.
        """
        if limit <= 0:
            return []

        # Marathi typed in Latin letters is read as Marathi before matching,
        # so "tu kon ahes" can find a fact written in Devanagari.
        from roman import normalise as roman_normalise

        query_tokens = list(dict.fromkeys(_tokens(roman_normalise(query))))
        if not query_tokens:
            return []

        unique_entries: list[MemoryEntry] = []
        seen_ids: set[str] = set()
        for entry in entries:
            if entry.id in seen_ids:
                continue
            seen_ids.add(entry.id)
            unique_entries.append(entry)

        if not unique_entries:
            return []

        documents = [_tokens(entry.content) for entry in unique_entries]
        document_frequency: dict[str, int] = {}
        for document in documents:
            for token in set(document):
                document_frequency[token] = document_frequency.get(token, 0) + 1

        query_weight = {
            token: math.log(1.0 + (len(unique_entries) + 0.5) /
                            (document_frequency.get(token, 0) + 0.5))
            for token in query_tokens
        }
        total_weight = sum(query_weight.values())
        if total_weight <= 0:
            return []

        normalized_query = _normalized_phrase(query)
        ranked: list[tuple[float, float, str, MemoryEntry]] = []

        for entry, document in zip(unique_entries, documents):
            document_tokens = set(document)
            matched = [
                token for token in query_tokens if _matches(token, document_tokens)
            ]
            if not matched:
                continue

            lexical_score = sum(query_weight[token] for token in matched) / total_weight
            normalized_content = _normalized_phrase(entry.content)
            phrase_bonus = 0.25 if (
                len(normalized_query) >= 4
                and normalized_query in normalized_content
            ) else 0.0
            score = lexical_score + phrase_bonus

            ranked.append(
                (score, _created_at_key(entry.created_at), entry.id, entry)
            )

        # A weak match is worse than no match: it puts a sentence in front of a
        # small model that has almost nothing to do with the question, and the
        # model answers it anyway. The best entry always survives; the weak tail
        # behind it does not.
        if ranked:
            best = max(item[0] for item in ranked)
            cut = max(min_score, best * RELATIVE_FLOOR)
            ranked = [item for item in ranked if item[0] >= cut]

        ranked.sort(key=lambda item: (-item[0], -item[1], item[2]))
        return [item[3] for item in ranked[:limit]]
