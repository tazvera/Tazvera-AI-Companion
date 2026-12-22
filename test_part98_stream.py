"""Part 98: words arrive as they are written, and the facts still arrive."""

import json

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Streamer:
    name = "streamer"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        return "एकच तुकडा."

    def generate_stream(self, message, language, context=""):
        self.contexts.append(context)
        for piece in ("फी ", "चेनवर ", "ठरते."):
            yield piece


def build(tmp_path):
    provider = Streamer()
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )
    return api, provider


def read_events(response) -> list[dict]:
    events = []
    for line in response.text.splitlines():
        if line.startswith("data: ") and line != "data: [DONE]":
            events.append(json.loads(line[6:]))
    return events


def test_the_answer_arrives_in_pieces(tmp_path):
    api, _ = build(tmp_path)

    response = api.post("/chat/stream", json={"message": "फी कशी ठरते ते सांगा", "language": "mr"})
    chunks = [event["chunk"] for event in read_events(response) if "chunk" in event]

    assert len(chunks) == 3
    assert "".join(chunks) == "फी चेनवर ठरते."


def test_the_last_event_carries_the_facts(tmp_path):
    api, _ = build(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी चेनवर ठरते", "source": "a @ 1"})

    response = api.post("/chat/stream", json={"message": "फी कशी ठरते ते सांगा", "language": "mr"})
    done = [event for event in read_events(response) if event.get("done")]

    assert done and done[0]["sources"]
    assert done[0]["sources"][0]["href"].startswith("/knowledge/item/")


def test_the_stream_is_not_a_thinner_answer(tmp_path):
    api, provider = build(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी चेनवर ठरते", "source": "a @ 1"})

    api.post("/chat/stream", json={"message": "फी कशी ठरते ते सांगा", "language": "mr"})

    assert "फी चेनवर ठरते" in provider.contexts[0]


def test_with_no_model_it_says_so(tmp_path):
    api = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )

    events = read_events(api.post("/chat/stream", json={"message": "फी कशी ठरते ते सांगा"}))

    assert events and "error" in events[0]
    assert "No local model" in events[0]["error"]
