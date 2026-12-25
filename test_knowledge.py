"""Facts with sources: stored, found by relevance, and never invented."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase, KnowledgeError
from main import create_app


def client(tmp_path) -> TestClient:
    return TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "knowledge.json"),
                ecosystem_seed=False,  # this file counts what it puts in itself
            )
        )
    )


# --- the store -------------------------------------------------------------


def test_an_entry_needs_a_title_and_a_body(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")

    with pytest.raises(KnowledgeError):
        store.add(title="", body="काहीतरी")
    with pytest.raises(KnowledgeError):
        store.add(title="शीर्षक", body="")


def test_an_entry_survives_a_restart(tmp_path):
    path = tmp_path / "k.json"
    KnowledgeBase(path=path).add(title="पुणे", body="पुणे हे महाराष्ट्रात आहे.", source="मराठी विश्वकोश")

    reopened = KnowledgeBase(path=path)

    assert [e.title for e in reopened.all()] == ["पुणे"]


def test_search_finds_by_word_overlap(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    store.add(title="पुणे", body="पुणे हे महाराष्ट्रात आहे.")
    store.add(title="पाऊस", body="पावसाळ्यात पाऊस पडतो.")

    hits = store.search("महाराष्ट्रात कोणतं शहर आहे?")

    assert [e.title for e in hits] == ["पुणे"]


def test_an_unrelated_query_finds_nothing(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    store.add(title="पुणे", body="पुणे हे महाराष्ट्रात आहे.")

    assert store.search("दोन आणि तीन किती?") == []


def test_the_context_names_the_source(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    store.add(title="पुणे", body="पुणे महाराष्ट्रात आहे.", source="मराठी विश्वकोश")

    context = store.as_context("पुणे कुठे आहे?")

    assert "source: मराठी विश्वकोश" in context
    assert "no source given" not in context


def test_an_entry_without_a_source_is_marked_as_the_persons_own(tmp_path):
    """Part 31: nothing is stored without provenance, even the person's own words."""
    store = KnowledgeBase(path=tmp_path / "k.json")
    store.add(title="पुणे", body="पुणे महाराष्ट्रात आहे.")

    assert "तुम्ही सांगितलं" in store.as_context("पुणे कुठे आहे?")


def test_a_corrupt_file_does_not_stop_the_start(tmp_path):
    path = tmp_path / "k.json"
    path.write_text("{not a list", encoding="utf-8")

    assert KnowledgeBase(path=path).all() == []


# --- through the API -------------------------------------------------------


def test_a_fact_is_added_and_listed(tmp_path):
    api = client(tmp_path)

    saved = api.post(
        "/knowledge",
        json={"title": "पुणे", "body": "पुणे महाराष्ट्रात आहे.", "source": "विश्वकोश"},
    )

    assert saved.status_code == 200
    listing = api.get("/knowledge").json()
    assert listing["count"] == 1
    assert listing["entries"][0]["source"] == "विश्वकोश"


def test_an_empty_title_is_refused(tmp_path):
    assert client(tmp_path).post("/knowledge", json={"title": "", "body": "काहीतरी"}).status_code == 422


def test_a_fact_can_be_deleted(tmp_path):
    api = client(tmp_path)
    saved = api.post("/knowledge", json={"title": "पुणे", "body": "पुणे महाराष्ट्रात आहे."}).json()

    assert api.delete(f"/knowledge/{saved['id']}").json()["deleted"] is True
    assert api.get("/knowledge").json()["count"] == 0


def test_the_limit_is_bounded(tmp_path):
    api = client(tmp_path)

    assert api.get("/knowledge", params={"limit": 0}).status_code == 422
    assert api.get("/knowledge", params={"limit": 101}).status_code == 422


def test_a_relevant_fact_reaches_the_provider(tmp_path):
    class Recorder:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "पुणे महाराष्ट्रात आहे असं मला सांगितलं गेलं आहे भाई."

    provider = Recorder()
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )
    api.post("/knowledge", json={"title": "पुणे", "body": "पुणे महाराष्ट्रात आहे.", "source": "विश्वकोश"})

    api.post("/chat", json={"message": "पुणे कुठे आहे ते सांग?"})

    assert "पुणे" in provider.contexts[0]
    assert "विश्वकोश" in provider.contexts[0]


def test_the_fact_file_is_never_committed():
    from pathlib import Path

    ignore = Path(".gitignore").read_text(encoding="utf-8")

    assert "knowledge.json" in ignore


# --- answer grounding (brain knowledge layer) ---------------------------------


def test_ground_answer_marks_ungrounded_when_no_hits(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    report = store.ground_answer("पुणे महाराष्ट्रात आहे.", hits=[])
    assert report["status"] == "no_hits"
    assert report["label"] == "GUESS"
    assert report["matched_ids"] == []


def test_ground_answer_marks_grounded_when_reply_uses_the_fact(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    entry = store.add(title="पुणे", body="पुणे महाराष्ट्रात आहे.", source="मराठी विश्वकोश")
    hits = store.search("पुणे कुठे आहे?")
    report = store.ground_answer("पुणे हे महाराष्ट्रात आहे.", hits=hits)
    assert report["status"] == "grounded"
    assert report["label"] == "SOURCE"
    assert entry.id in report["matched_ids"]


def test_ground_answer_marks_ungrounded_when_reply_ignores_hits(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    store.add(title="पुणे", body="पुणे महाराष्ट्रात आहे.", source="विश्वकोश")
    hits = store.search("पुणे कुठे आहे?")
    report = store.ground_answer("आज पाऊस पडतोय.", hits=hits)
    assert report["status"] == "ungrounded"
    assert report["label"] == "UNSOURCED"
    assert report["matched_ids"] == []


def test_ground_answer_ignores_stopwords_and_short_tokens(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    entry = store.add(title="Python", body="Python is a programming language used for AI.")
    hits = [entry]
    # "is" alone must not count as grounding
    report = store.ground_answer("This is fine weather today in the city.", hits=hits)
    assert report["status"] == "ungrounded"


def test_conflicts_among_hits_are_reported(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    store.add(title="fee: network", body="The network fee is 2 percent.")
    store.add(title="fee: network", body="The network fee is 5 percent.")
    hits = store.current()
    conflicts = store.conflicts_among(hits)
    assert len(conflicts) >= 1
    assert conflicts[0]["subject"]
