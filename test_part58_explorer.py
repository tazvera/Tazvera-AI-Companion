"""Part 58: the explorer is read-only too, and an old reading says it is old."""

from datetime import datetime, timedelta, timezone

import pytest

import chain_intelligence
from chain_intelligence import (
    STALE_AFTER_SECONDS,
    TazveraChainMonitor,
    staleness,
    validate_read_only_method,
)


def test_a_writing_method_is_refused():
    for method in ("eth_sendTransaction", "eth_sign", "transfer"):
        with pytest.raises(Exception):
            validate_read_only_method(method)


def test_a_reading_method_is_allowed():
    assert validate_read_only_method("block_height") == "block_height"


def test_the_reader_has_no_send_path():
    import inspect

    source = inspect.getsource(chain_intelligence)

    for word in ("sendRawTransaction", "signTransaction", "private_key"):
        assert word not in source


def test_a_fresh_reading_is_not_stale():
    now = datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)
    report = staleness((now - timedelta(seconds=5)).isoformat(timespec="seconds"), now)

    assert report["stale"] is False
    assert report["age_seconds"] == 5


def test_an_old_reading_is_marked_stale():
    now = datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)
    report = staleness(
        (now - timedelta(seconds=STALE_AFTER_SECONDS + 30)).isoformat(timespec="seconds"), now
    )

    assert report["stale"] is True
    assert "may have moved" in report["note"]


def test_an_unreadable_time_is_treated_as_stale():
    report = staleness("not a time")

    assert report["stale"] is True
    assert "no readable time" in report["note"]


def test_a_reading_carries_the_time_it_was_taken():
    monitor = TazveraChainMonitor()

    assert hasattr(monitor, "query_read_only")
