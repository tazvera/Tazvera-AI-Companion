"""Part 43: a thin answer is asked for again, once."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

LONG_QUESTION = "मला व्यवहाराची फी कशी ठरते आणि ती कधी बदलते हे सविस्तर समजावून सांगा"


class FixesItself:
    name = "fixer"

    def __init__(self):
        self.calls = 0

    def generate(self, message, language, context=""):
        self.calls += 1
        if "[Correction]" in context:
            return "फी चेनवर ठरते आणि प्रत्येक व्यवहारात ती वेगळी दिसते, कारण ती नेटवर्कच्या ठरावावर अवलंबून असते."
        return "ठीक."


class StaysThin:
    name = "thin"

    def generate(self, message, language, context=""):
        return "ठीक."


def build(tmp_path, provider):
    return TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )


def test_a_thin_answer_is_asked_for_again(tmp_path):
    provider = FixesItself()
    api = build(tmp_path, provider)

    body = api.post("/chat", json={"message": LONG_QUESTION, "language": "mr"}).json()

    assert provider.calls >= 2
    assert "नेटवर्कच्या ठरावावर" in body["reply"]


def test_an_answer_that_stays_thin_is_labelled(tmp_path):
    api = build(tmp_path, StaysThin())

    body = api.post("/chat", json={"message": LONG_QUESTION, "language": "mr"}).json()

    assert any("thin" in issue.lower() for issue in body["self_check_issues"])


def test_a_short_question_does_not_trigger_it(tmp_path):
    provider = StaysThin()
    api = build(tmp_path, provider)

    body = api.post("/chat", json={"message": "फी किती?", "language": "mr"}).json()

    assert not any("thin" in issue.lower() for issue in body["self_check_issues"])
