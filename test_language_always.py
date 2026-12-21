"""Part 1: the answer comes back in the language the question was asked in."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app

CASES = [
    ("माझं नाव दत्तू आहे आणि मला मदत हवी आहे", "mr"),
    ("मेरा नाम दत्तू है और मुझे मदद चाहिए", "hi"),
    ("My name is Dattu and I need some help today", "en"),
]


class Echo:
    """A model that answers in whatever language it was told to use."""

    name = "echo"

    def __init__(self):
        self.seen = []

    def generate(self, message, language, context=""):
        self.seen.append(language)
        return {"mr": "ठीक आहे, सांगा.", "hi": "ठीक है, बताइए।", "en": "All right, tell me."}.get(
            language, "ok"
        )


@pytest.mark.parametrize("message,expected", CASES)
def test_auto_answers_in_the_language_asked(tmp_path, message, expected):
    provider = Echo()
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )

    body = client.post("/chat", json={"message": message, "language": "auto"}).json()

    assert body["language"] == expected
    assert expected in provider.seen


@pytest.mark.parametrize("message,expected", CASES)
def test_an_explicit_choice_is_never_overridden(tmp_path, message, expected):
    provider = Echo()
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )

    body = client.post("/chat", json={"message": message, "language": expected}).json()

    assert body["language"] == expected
