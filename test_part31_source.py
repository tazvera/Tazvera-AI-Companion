"""Part 31: nothing is stored without saying where it came from."""

import pytest

from knowledge_base import KnowledgeBase, KnowledgeError


def test_a_shipped_fact_without_a_source_is_refused(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))

    with pytest.raises(KnowledgeError, match="needs a source"):
        store.add(title="फी", body="फी चेनवर ठरते", origin="shipped")


def test_a_shipped_fact_with_a_source_is_kept(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))

    entry = store.add(
        title="फी", body="फी चेनवर ठरते", source="tazvera/chain @ ec5e3c0", origin="shipped"
    )

    assert entry.source.startswith("tazvera/chain")


def test_what_the_person_told_is_its_own_source(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))

    entry = store.add(title="माझं गाव", body="नाशिक")

    assert entry.source == "तुम्ही सांगितलं"
