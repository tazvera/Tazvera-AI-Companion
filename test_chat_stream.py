"""The answer arrives while it is being written."""

import json

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class StreamingProvider:
    name = "streamer"

    def generate_stream(self, message, language, context=""):
        for piece in ("नमस्कार", " भाऊ", ", काय करतोस?"):
            yield piece


class PlainProvider:
    name = "plain"

    def generate(self, message, language, context=""):
        return "एकच उत्तर"


def parse(body: str):
    events = []
    for line in body.splitlines():
        if line.startswith("data: "):
            payload = line[len("data: "):]
            events.append(payload if payload == "[DONE]" else json.loads(payload))
    return events


def test_the_chunks_arrive_in_order(tmp_path):
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=StreamingProvider(),
        )
    )

    response = client.post("/chat/stream", json={"message": "नमस्कार", "language": "mr"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    events = parse(response.text)
    assert events[-1] == "[DONE]"
    # Part 98 adds a final event carrying the sources; only chunks are text.
    text = "".join(
        event["chunk"] for event in events if isinstance(event, dict) and "chunk" in event
    )
    assert text == "नमस्कार भाऊ, काय करतोस?"


def test_a_provider_that_cannot_stream_still_answers(tmp_path):
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=PlainProvider(),
        )
    )

    events = parse(client.post("/chat/stream", json={"message": "नमस्कार"}).text)

    assert events[0]["chunk"] == "एकच उत्तर"
    assert events[-1] == "[DONE]"


def test_a_failure_is_reported_as_an_error_event(tmp_path):
    class Broken:
        name = "broken"

        def generate_stream(self, message, language, context=""):
            raise RuntimeError("no local model")
            yield ""  # pragma: no cover

    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Broken(),
        )
    )

    events = parse(client.post("/chat/stream", json={"message": "नमस्कार"}).text)

    assert "no local model" in events[0]["error"]


def test_the_stream_is_documented():
    from pathlib import Path

    doc = (Path(__file__).resolve().parent / "docs" / "STREAMING.md").read_text(encoding="utf-8")

    assert "POST /chat/stream" in doc
    assert "[DONE]" in doc
    assert "does not save memory" in doc


def test_without_a_model_the_error_is_a_sentence(tmp_path):
    client = TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )

    events = parse(client.post("/chat/stream", json={"message": "नमस्कार"}).text)

    assert "No local model is connected" in events[0]["error"]
    assert "ollama pull" in events[0]["error"]
    assert "NoneType" not in events[0]["error"]
