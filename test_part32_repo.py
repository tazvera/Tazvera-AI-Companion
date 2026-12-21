"""Part 32: a shipped fact names its repository and its commit."""

from knowledge_base import KnowledgeBase, split_source


def test_a_source_line_is_split():
    assert split_source("tazvera/tazvera-chain @ ec5e3c0") == ("tazvera/tazvera-chain", "ec5e3c0")


def test_a_plain_source_has_no_commit():
    assert split_source("https://docs.example.org/fees") == ("https://docs.example.org/fees", "")


def test_an_empty_source_is_empty(tmp_path):
    assert split_source("") == ("", "")


def test_a_stored_fact_carries_both(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))

    entry = store.add(
        title="फी",
        body="फी चेनवर ठरते",
        source="tazvera/tazvera-chain @ ec5e3c0",
        origin="shipped",
    )

    assert entry.repository == "tazvera/tazvera-chain"
    assert entry.commit == "ec5e3c0"


def test_what_the_person_told_has_no_repository(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))

    entry = store.add(title="माझं गाव", body="नाशिक")

    assert entry.repository == ""
    assert entry.commit == ""
