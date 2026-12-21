"""Part 42: a looping answer is caught and corrected once."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from reasoning import _repeats_itself

LOOP = "फी चेनवर ठरते आणि बदलते " * 6


def test_a_loop_is_recognised():
    assert _repeats_itself(LOOP) is True


def test_normal_emphasis_is_not_a_loop():
    assert _repeats_itself("फी चेनवर ठरते. ती व्यवहाराच्या वेळी दिसते. ती बदलू शकते.") is False


class FixesItself:
    name = "fixer"

    def __init__(self):
        self.calls = 0

    def generate(self, message, language, context=""):
        self.calls += 1
        if "[Correction]" in context:
            return "फी चेनवर ठरते आणि व्यवहाराच्या वेळी दिसते."
        return LOOP


class NeverStops:
    name = "looper"

    def generate(self, message, language, context=""):
        return LOOP


def build(tmp_path, provider):
    return TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )


def test_the_clean_second_answer_is_kept(tmp_path):
    provider = FixesItself()
    api = build(tmp_path, provider)

    body = api.post(
        "/chat", json={"message": "व्यवहाराची फी कशी ठरते हे सांगा", "language": "mr"}
    ).json()

    assert "व्यवहाराच्या वेळी दिसते" in body["reply"]
    assert provider.calls >= 2


def test_an_answer_that_keeps_looping_is_labelled(tmp_path):
    api = build(tmp_path, NeverStops())

    body = api.post(
        "/chat", json={"message": "व्यवहाराची फी कशी ठरते हे सांगा", "language": "mr"}
    ).json()

    assert any("repeats" in issue.lower() for issue in body["self_check_issues"])
