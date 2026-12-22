"""Part 35: a fact is corrected, and the old one is kept as history."""

from knowledge_base import KnowledgeBase


def test_a_correction_keeps_the_old_fact(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    old = store.add(title="fees: फी", body="फी 10 आहे", source="tazvera/chain @ aaa", origin="shipped")

    new = store.correct(old.id, title="fees: फी", body="फी 12 आहे", source="tazvera/chain @ bbb")

    everything = {entry.id: entry for entry in store.all()}
    # Part 80: the id stays with the fact, so the new words keep it and the old
    # words are kept under a version id.
    assert new.id == old.id
    assert everything[new.supersedes].body == "फी 10 आहे", "history keeps the old words"
    assert everything[new.supersedes].superseded_by == old.id


def test_the_answer_uses_the_correction_only(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    old = store.add(title="fees: फी", body="फी 10 आहे", source="tazvera/chain @ aaa", origin="shipped")
    store.correct(old.id, title="fees: फी", body="फी 12 आहे", source="tazvera/chain @ bbb")

    context = store.as_context("फी किती आहे", limit=3)

    assert "फी 12 आहे" in context
    assert "फी 10 आहे" not in context


def test_correcting_something_that_does_not_exist_is_refused(tmp_path):
    import pytest

    from knowledge_base import KnowledgeError

    store = KnowledgeBase(path=str(tmp_path / "k.json"))

    with pytest.raises(KnowledgeError):
        store.correct("nope", title="x", body="y")
