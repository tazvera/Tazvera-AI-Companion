"""Part 99: a placeholder says it is a placeholder, on the bubble."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_answer_is_marked_as_a_placeholder(tmp_path):
    body = client(tmp_path).post("/chat", json={"message": "नमस्कार, कसे आहात?"}).json()

    assert body["status"] == "brain_not_connected"
    assert body["placeholder"] is True


def test_a_real_answer_is_not_marked(tmp_path):
    class Echo:
        name = "echo"

        def generate(self, message, language, context=""):
            return "मी ठीक आहे, धन्यवाद."

    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=Echo(),
        )
    )

    body = api.post("/chat", json={"message": "नमस्कार, कसे आहात?"}).json()

    assert body["placeholder"] is False


def test_the_bubble_shows_the_mark(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "placeholderMark" in page
    assert "no model connected" in page
    assert "body.placeholder" in page
