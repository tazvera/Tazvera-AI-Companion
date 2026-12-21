"""The plan reaches the model before it answers, and is shown to the caller."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Recorder:
    name = "recorder"

    def __init__(self):
        self.contexts = []

    def generate(self, message, language, context=""):
        self.contexts.append(context)
        return "ठीक आहे."


def client(tmp_path, **overrides):
    provider = Recorder()
    api = TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False, **overrides
            ),
            provider=provider,
        )
    )
    return api, provider


def test_the_plan_is_in_the_context_before_the_answer(tmp_path):
    api, provider = client(tmp_path)

    body = api.post(
        "/chat", json={"message": "चेन आणि वॉलेट यात काय फरक आहे?", "language": "mr"}
    ).json()

    assert body["reasoning_steps"], "no steps were returned"
    assert any("[Reasoning plan]" in context for context in provider.contexts)


def test_the_steps_are_plain_and_numbered(tmp_path):
    api, _ = client(tmp_path)

    body = api.post("/chat", json={"message": "मला वॉलेट कसं सुरू करायचं?", "language": "mr"}).json()

    assert all(step[0].isdigit() for step in body["reasoning_steps"])


def test_the_plan_can_be_switched_off(tmp_path):
    api, provider = client(tmp_path, reasoning_plan_enabled=False)

    body = api.post("/chat", json={"message": "मला वॉलेट कसं सुरू करायचं?", "language": "mr"}).json()

    assert body["reasoning_steps"] == []
    assert all("[Reasoning plan]" not in context for context in provider.contexts)
