"""Regression coverage for split provider and platform credentials in SSE output."""

import json

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class SplitSecretProvider:
    name = "split-secret-provider"

    def __init__(self, secret):
        self.secret = secret

    def generate_stream(self, message, language, context=""):
        split = min(len(self.secret), self.secret.find("-") + 5 if "-" in self.secret else 8)
        yield "safe prefix " + self.secret[:split]
        yield self.secret[split:] + " safe suffix"


def parse_events(body):
    events = []
    for line in body.splitlines():
        if line.startswith("data: "):
            value = line[6:]
            events.append(value if value == "[DONE]" else json.loads(value))
    return events


@pytest.mark.parametrize(
    "secret",
    [
        "sk-ant-" + "a" * 24,
        "sk-proj-" + "b" * 24,
        "gho_" + "c" * 24,
        "github_pat_" + "d" * 25,
        "xoxb-" + "e" * 20,
        "AKIA" + "F" * 16,
        "glpat-" + "g" * 24,
        "npm_" + "h" * 24,
        "eyJ" + "i" * 8 + "." + "j" * 8 + "." + "k" * 8,
    ],
)
def test_stream_redacts_new_token_families_when_split_between_chunks(tmp_path, secret):
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "knowledge.json"), ecosystem_seed=False),
            provider=SplitSecretProvider(secret),
        )
    )
    response = client.post("/chat/stream", json={"message": "explain this"})
    assert response.status_code == 200

    events = parse_events(response.text)
    answer = "".join(
        event["chunk"]
        for event in events
        if isinstance(event, dict) and "chunk" in event
    )
    assert secret not in answer
    assert "***REDACTED***" in answer
    assert "safe prefix " in answer
    assert " safe suffix" in answer
