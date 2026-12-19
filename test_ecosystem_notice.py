"""A chain question with nothing documented says so, in the reply itself."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

ANSWER = "ट्रांझॅक्शनची फी नेटवर्कवर ठरते भाई."


class Model:
    name = "model"

    def generate(self, message, language, context=""):
        return ANSWER


def api(tmp_path) -> TestClient:
    return TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "knowledge.json"), ecosystem_seed=False),
            provider=Model(),
        )
    )


def test_a_fee_question_with_nothing_documented_says_so(tmp_path):
    body = api(tmp_path).post(
        "/chat", json={"message": "ट्रांझॅक्शनची फी किती आहे?"}
    ).json()

    assert "अधिकृत नोंद नाही" in body["reply"]
    assert any("No documented facts" in issue for issue in body["self_check_issues"])


def test_a_documented_topic_gets_no_note(tmp_path):
    client = api(tmp_path)
    client.post(
        "/ecosystem/facts",
        json={
            "topic": "fees",
            "title": "फी",
            "body": "ट्रांझॅक्शनची फी वॉलेटमध्ये दिसते.",
            "source": "Tazvera docs",
        },
    )

    body = client.post("/chat", json={"message": "ट्रांझॅक्शनची फी किती आहे?"}).json()

    assert "अधिकृत नोंद नाही" not in body["reply"]


def test_ordinary_chat_gets_no_note(tmp_path):
    body = api(tmp_path).post("/chat", json={"message": "नमस्कार, कसे आहात?"}).json()

    assert "अधिकृत नोंद नाही" not in body["reply"]
