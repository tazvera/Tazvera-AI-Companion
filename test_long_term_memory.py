"""Long-term event memory — persists past events beyond the 6-turn window.

Does not rewrite conversation.py or memory.py. Encrypted at rest, consent required.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from cryptography.fernet import Fernet


def _key() -> str:
    return Fernet.generate_key().decode()


def test_save_requires_consent(tmp_path: Path):
    from long_term_memory import EncryptedEventStore, EventConsentError

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    with pytest.raises(EventConsentError):
        store.save_event(
            summary="Met Ramesh at the market",
            detail="Discussed tea prices",
            user_consent=False,
        )


def test_save_and_list_roundtrip(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    entry = store.save_event(
        summary="Bought masala for chai",
        detail="From the shop near the station",
        language="en",
        occurred_at="2026-01-10T09:00:00+00:00",
        user_consent=True,
    )
    assert entry.id
    assert entry.summary == "Bought masala for chai"
    listed = store.list_events()
    assert len(listed) == 1
    assert listed[0].detail == "From the shop near the station"


def test_list_is_newest_first(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    store.save_event(
        summary="Old event",
        detail="a",
        occurred_at="2025-01-01T00:00:00+00:00",
        user_consent=True,
    )
    store.save_event(
        summary="New event",
        detail="b",
        occurred_at="2026-06-01T00:00:00+00:00",
        user_consent=True,
    )
    summaries = [e.summary for e in store.list_events()]
    assert summaries[0] == "New event"
    assert summaries[1] == "Old event"


def test_search_finds_old_event_by_keyword(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    store.save_event(
        summary="Trip to Pune",
        detail="Visited Shaniwar Wada with family",
        language="en",
        occurred_at="2024-12-01T00:00:00+00:00",
        user_consent=True,
    )
    store.save_event(
        summary="Office meeting",
        detail="Budget review",
        occurred_at="2026-01-01T00:00:00+00:00",
        user_consent=True,
    )
    hits = store.search_events("Pune family")
    assert len(hits) == 1
    assert "Pune" in hits[0].summary


def test_search_marathi_preserved(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    store.save_event(
        summary="बाजारात भेट",
        detail="रमेश भेटला, चहाच्या किंमतीबद्दल बोललो",
        language="mr",
        user_consent=True,
    )
    hits = store.search_events("रमेश चहा")
    assert len(hits) == 1
    assert hits[0].language == "mr"
    assert "रमेश" in hits[0].detail


def test_search_hindi_preserved(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    store.save_event(
        summary="दिल्ली यात्रा",
        detail="लाल किला घूमने गए",
        language="hi",
        user_consent=True,
    )
    hits = store.search_events("दिल्ली किला")
    assert len(hits) == 1


def test_empty_search_returns_empty(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    store.save_event(summary="x", detail="y", user_consent=True)
    assert store.search_events("   ") == []


def test_limit_caps_results(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    for i in range(5):
        store.save_event(
            summary=f"Event {i}",
            detail=f"detail {i} shared-token",
            user_consent=True,
        )
    hits = store.search_events("shared-token", limit=2)
    assert len(hits) == 2


def test_delete_and_wipe(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    e = store.save_event(summary="t", detail="d", user_consent=True)
    assert store.delete_event(e.id) is True
    assert store.list_events() == []
    store.save_event(summary="a", detail="b", user_consent=True)
    store.save_event(summary="c", detail="d", user_consent=True)
    assert store.wipe_all_events() == 2
    assert store.list_events() == []


def test_wrong_key_cannot_read(tmp_path: Path):
    from long_term_memory import EncryptedEventStore, EventKeyError

    path = str(tmp_path / "events.db")
    store = EncryptedEventStore(path, _key())
    store.save_event(summary="secret", detail="hidden", user_consent=True)
    other = EncryptedEventStore(path, Fernet.generate_key().decode())
    with pytest.raises(EventKeyError):
        other.list_events()


def test_context_formatter_includes_old_event(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    store = EncryptedEventStore(str(tmp_path / "events.db"), _key())
    store.save_event(
        summary="Graduation day",
        detail="Finished college in Nagpur",
        occurred_at="2019-05-20T00:00:00+00:00",
        user_consent=True,
    )
    ctx = store.as_context(query="Nagpur college", limit=3)
    assert "Graduation" in ctx or "Nagpur" in ctx
    assert "Long-term" in ctx or "event" in ctx.lower()


def test_conversation_window_unchanged():
    """Long-term module must not alter the 6-turn conversation store."""
    from conversation import ConversationStore, MAX_TURNS

    assert MAX_TURNS == 6
    store = ConversationStore()
    for i in range(10):
        store.add("s1", "user", f"msg {i}")
    assert len(store.recent("s1")) == 6


def test_plaintext_not_on_disk(tmp_path: Path):
    from long_term_memory import EncryptedEventStore

    path = tmp_path / "events.db"
    store = EncryptedEventStore(str(path), _key())
    store.save_event(
        summary="Secret birthday plan",
        detail="Do not store in cleartext",
        user_consent=True,
    )
    raw = path.read_bytes()
    assert b"Secret birthday plan" not in raw
    assert b"Do not store in cleartext" not in raw
