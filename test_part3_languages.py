"""Part 3: say so instead of drifting into a language it cannot write."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


class Echo:
    name = "echo"

    def generate(self, message, language, context=""):
        return "All right, tell me."


def client(tmp_path):
    return TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Echo(),
        )
    )


def test_an_unsupported_language_is_refused_with_a_reason(tmp_path):
    """A language it cannot write is refused at the door, not half-written."""
    response = client(tmp_path).post(
        "/chat", json={"message": "வணக்கம், எப்படி இருக்கிறீர்கள்", "language": "ta"}
    )

    assert response.status_code == 422


class Drifting:
    """A model that answers in English whatever it is asked."""

    name = "drifting"

    def generate(self, message, language, context=""):
        return "This is a long English answer that ignores the language asked for."


def test_a_reply_that_will_not_correct_itself_is_labelled(tmp_path):
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Drifting(),
        )
    )

    body = api.post("/chat", json={"message": "माझं नाव दत्तू आहे आणि मला मदत हवी आहे", "language": "mr"}).json()

    assert body["language_mismatch"] is True
    assert "came back in another language" in body["notice"]


def test_the_three_supported_languages_get_no_notice(tmp_path):
    for language in ("mr", "hi", "en"):
        body = client(tmp_path).post(
            "/chat", json={"message": "नमस्कार कसं आहेस", "language": language}
        ).json()

        assert body["notice"] is None, language


def test_auto_gets_no_notice(tmp_path):
    body = client(tmp_path).post(
        "/chat", json={"message": "नमस्कार कसं आहेस", "language": "auto"}
    ).json()

    assert body["notice"] is None
