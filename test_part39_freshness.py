"""Part 39: an answer says when the fact behind it was last checked."""

from knowledge_base import KnowledgeBase


def test_a_stored_fact_records_the_day_it_was_checked(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))

    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")

    assert entry.checked_at, "no date recorded"


def test_the_context_shows_the_date(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")

    context = store.as_context("फी किती आहे", limit=2)

    assert "(checked " in context


def test_an_older_fact_without_a_date_says_nothing_about_it(tmp_path):
    from dataclasses import replace

    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store._entries = [replace(entry, checked_at="")]

    context = store.as_context("फी किती आहे", limit=2)

    assert "(checked" not in context
