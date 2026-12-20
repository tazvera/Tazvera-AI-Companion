"""A fresh install already knows the chain, because the facts ship with it."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from config import Settings
from ecosystem_seed import SEED_MARKER, seed
from knowledge_base import KnowledgeBase
from main import create_app

FACTS = Path(__file__).resolve().parent / "training" / "ecosystem_facts.jsonl"


def test_seeding_adds_every_shipped_fact(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")

    added = seed(store, FACTS)

    assert added == len([l for l in FACTS.read_text(encoding="utf-8").splitlines() if l.strip()])
    assert any(entry.source == SEED_MARKER for entry in store.all())


def test_seeding_twice_does_not_duplicate(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    seed(store, FACTS)
    count = len(store.all())

    assert seed(store, FACTS) == 0
    assert len(store.all()) == count


def test_a_fresh_app_can_answer_chain_questions(tmp_path):
    client = TestClient(create_app(Settings(knowledge_path=str(tmp_path / "k.json"))))

    body = client.get("/ecosystem/eval").json()

    assert body["total"] >= 30
    assert body["answered"] == body["total"], "the shipped facts answer every question"


def test_what_the_person_adds_is_not_overwritten(tmp_path):
    store = KnowledgeBase(path=tmp_path / "k.json")
    seed(store, FACTS)
    store.add(title="fees: my note", body="माझी स्वतःची नोंद.", source="माझा स्रोत")

    seed(store, FACTS)

    assert any(entry.title == "fees: my note" for entry in store.all())


def test_a_changed_fact_file_is_picked_up(tmp_path):
    """An install that was seeded once must not keep a stale copy for ever."""
    facts = tmp_path / "facts.jsonl"
    facts.write_text(
        '{"topic": "fees", "title": "Old", "body": "old text", "source": "tazvera/x @ 1"}',
        encoding="utf-8",
    )
    store = KnowledgeBase(path=tmp_path / "k.json")
    seed(store, facts)

    facts.write_text(
        '{"topic": "fees", "title": "New", "body": "new text", "source": "tazvera/x @ 2"}',
        encoding="utf-8",
    )
    added = seed(store, facts)

    titles = [entry.title for entry in store.all()]
    assert added == 1
    assert any("New" in title for title in titles)
    assert not any("Old" in title for title in titles)


def test_refreshing_keeps_what_the_person_wrote(tmp_path):
    facts = tmp_path / "facts.jsonl"
    facts.write_text('{"topic": "fees", "title": "A", "body": "a", "source": "tazvera/x @ 1"}', encoding="utf-8")
    store = KnowledgeBase(path=tmp_path / "k.json")
    seed(store, facts)
    store.add(title="fees: mine", body="माझी नोंद", source="माझा स्रोत")

    facts.write_text('{"topic": "fees", "title": "B", "body": "b", "source": "tazvera/x @ 2"}', encoding="utf-8")
    seed(store, facts)

    assert any(entry.title == "fees: mine" for entry in store.all())
