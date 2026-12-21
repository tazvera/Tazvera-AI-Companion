"""Part 47: one correction per turn, and the failure is said out loud."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

LOOP_IN_WRONG_LANGUAGE = "This answer keeps repeating the same words again and again " * 5


class AlwaysWrong:
    name = "wrong"

    def __init__(self):
        self.calls = 0

    def generate(self, message, language, context=""):
        self.calls += 1
        return LOOP_IN_WRONG_LANGUAGE


def test_only_one_retry_happens_in_a_turn(tmp_path):
    provider = AlwaysWrong()
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )

    api.post("/chat", json={"message": "मला व्यवहाराची फी समजावून सांगा", "language": "mr"})

    assert provider.calls == 2, f"expected one retry, got {provider.calls} calls"


def test_the_answer_says_the_correction_failed(tmp_path):
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=AlwaysWrong(),
        )
    )

    body = api.post(
        "/chat", json={"message": "मला व्यवहाराची फी समजावून सांगा", "language": "mr"}
    ).json()

    assert body["notice"], "a failed correction must be visible"
