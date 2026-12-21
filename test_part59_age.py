"""Part 59: the chain page says how old its readings are."""

from datetime import datetime, timedelta, timezone

from chain_page import readings_block, render


def test_a_fresh_reading_shows_seconds():
    now = datetime.now(timezone.utc)
    block = readings_block(
        [{"label": "block height", "fetched_at": (now - timedelta(seconds=5)).isoformat()}]
    )

    assert "block height" in block
    assert "seconds ago" in block
    assert 'class="stale"' not in block


def test_an_old_reading_is_marked():
    old = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    block = readings_block([{"label": "peer count", "fetched_at": old}])

    assert 'class="stale"' in block
    assert "minutes ago" in block


def test_no_readings_means_no_block():
    assert readings_block([]) == ""


def test_the_page_still_renders_without_readings():
    page = render({"fees": 2})

    assert "<html" in page
    assert "fees" in page
