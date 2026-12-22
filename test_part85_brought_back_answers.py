"""Part 85: what answers is the version that was brought back."""

from fastapi.testclient import TestClient

from config import Settings
from knowledge_base import KnowledgeBase
from main import create_app


class Recorder:
    name = "recorder"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "फी चेनवर ठरते असे नोंदीत आहे."


def build(tmp_path):
    provider = Recorder()
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )
    return api, provider


def test_the_brought_back_sentence_is_the_one_sent(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")
    store.restore_version(entry.id, f"{entry.id}#v1")

    api, provider = build(tmp_path)
    api.post("/chat", json={"message": "व्यवहाराची फी किती आहे हे सांगा", "language": "mr"})

    sent = provider.contexts[0]
    assert "फी 10 आहे" in sent
    assert "फी 12 आहे" not in sent


def test_the_replaced_sentence_is_still_kept(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")
    store.restore_version(entry.id, f"{entry.id}#v1")

    sentences = {item.body for item in store.all()}

    assert "फी 12 आहे" in sentences, "the replaced sentence must still exist"


def test_the_search_returns_only_the_current_one(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")
    store.restore_version(entry.id, f"{entry.id}#v1")

    hits = store.search("फी किती", limit=5)

    assert [hit.body for hit in hits] == ["फी 10 आहे"]


def test_the_answer_names_the_fact_with_its_stable_id(tmp_path):
    store = KnowledgeBase(path=str(tmp_path / "k.json"))
    entry = store.add(title="fees: फी", body="फी 10 आहे", source="a @ 1", origin="shipped")
    store.correct(entry.id, title="fees: फी", body="फी 12 आहे")
    store.restore_version(entry.id, f"{entry.id}#v1")

    api, _ = build(tmp_path)
    body = api.post(
        "/chat", json={"message": "व्यवहाराची फी किती आहे हे सांगा", "language": "mr"}
    ).json()

    assert body["sources"][0]["id"] == entry.id
