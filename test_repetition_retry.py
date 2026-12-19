"""A loop gets one stricter attempt, not just a note."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

LOOP = "मी तुला सांगतो की हे काम आहे " * 6
CLEAN = "हे काम सोपं आहे. आधी एक पाऊल कर, मग पुढचं."


class LoopingModel:
    name = "looper"

    def __init__(self):
        self.calls = []

    def generate(self, message, language, context=""):
        self.calls.append(context)
        return LOOP if len(self.calls) == 1 else CLEAN


def api(provider) -> TestClient:
    return TestClient(create_app(Settings(knowledge_path="knowledge.json"), provider=provider))


def test_a_loop_is_retried_once_with_a_stricter_instruction():
    model = LoopingModel()

    body = api(model).post("/chat", json={"message": "हे काम कसं करायचं ते सांग."}).json()

    assert body["reply"] == CLEAN
    assert len(model.calls) == 2
    assert "Do not repeat the same words." in model.calls[1]
    assert not any("repeats itself" in issue for issue in body["self_check_issues"])


def test_a_model_that_loops_twice_is_still_reported():
    class AlwaysLoops:
        name = "looper"

        def generate(self, message, language, context=""):
            return LOOP

    body = api(AlwaysLoops()).post("/chat", json={"message": "हे काम कसं करायचं ते सांग."}).json()

    assert any("repeats itself" in issue for issue in body["self_check_issues"])


def test_a_clean_answer_is_not_retried():
    class Clean:
        name = "clean"

        def __init__(self):
            self.calls = 0

        def generate(self, message, language, context=""):
            self.calls += 1
            return CLEAN

    model = Clean()
    api(model).post("/chat", json={"message": "हे काम कसं करायचं ते सांग."})

    assert model.calls == 1
