"""Part 26: on request, the exact context that reached the model."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "ठीक आहे."


def build(tmp_path):
    provider = Echo()
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )
    return api, provider


def test_nothing_is_returned_unless_it_is_asked_for(tmp_path):
    api, _ = build(tmp_path)

    body = api.post("/chat", json={"message": "नमस्कार, कसे आहात?"}).json()

    assert body["context_sent"] is None


def test_the_context_is_returned_exactly_as_sent(tmp_path):
    api, provider = build(tmp_path)
    api.post("/knowledge", json={"title": "फी", "body": "फी चेनवर ठरते", "source": "tazvera/chain @ 1"})

    body = api.post(
        "/chat",
        json={"message": "व्यवहाराची फी किती आहे आणि ती कशी ठरते?", "explain": True},
    ).json()

    assert body["context_sent"] == provider.contexts[0]
    assert "फी चेनवर ठरते" in body["context_sent"]
