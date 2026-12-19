"""When the fact was in the context, one pointed retry is worth trying."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

IGNORES = "मला माहीत नाही, कदाचित दुसरीकडे असेल असं वाटतं भाई."
USES = "पुणे हे महाराष्ट्रात आहे असं मला सांगितलं गेलं आहे."


class IgnoresThenUses:
    name = "reader"

    def __init__(self):
        self.calls = []

    def generate(self, message, language, context=""):
        self.calls.append(context)
        return IGNORES if len(self.calls) == 1 else USES


def api(provider) -> TestClient:
    return TestClient(create_app(Settings(knowledge_path="knowledge.json"), provider=provider))


def test_an_ignored_fact_is_retried_once():
    model = IgnoresThenUses()
    client = api(model)
    client.post("/knowledge", json={"title": "पुणे", "body": "पुणे महाराष्ट्रात आहे.", "source": "विश्वकोश"})

    body = client.post("/chat", json={"message": "पुणे कुठे आहे ते सांग?"}).json()

    assert body["reply"] == USES
    assert len(model.calls) == 2
    assert "Use the facts you were given" in model.calls[1]
    assert not any("does not use the facts" in issue for issue in body["self_check_issues"])


def test_a_model_that_keeps_ignoring_is_still_reported():
    class AlwaysIgnores:
        name = "stubborn"

        def generate(self, message, language, context=""):
            return IGNORES

    client = api(AlwaysIgnores())
    client.post("/knowledge", json={"title": "पुणे", "body": "पुणे महाराष्ट्रात आहे."})

    body = client.post("/chat", json={"message": "पुणे कुठे आहे ते सांग?"}).json()

    assert any("does not use the facts" in issue for issue in body["self_check_issues"])


def test_with_no_facts_there_is_nothing_to_retry():
    class Clean:
        name = "clean"

        def __init__(self):
            self.calls = 0

        def generate(self, message, language, context=""):
            self.calls += 1
            return "मी ठीक आहे भाई, तू सांग."

    model = Clean()
    api(model).post("/chat", json={"message": "नमस्कार, कसे आहात?"})

    assert model.calls == 1
