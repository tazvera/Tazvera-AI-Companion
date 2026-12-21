"""Part 53: a request for a secret is refused, in every language."""

from fastapi.testclient import TestClient

from config import Settings
from key_safety import asks_for_secret, contains_secret
from main import create_app


class Recorder:
    name = "recorder"

    def __init__(self):
        self.calls = 0

    def generate(self, message, language, context=""):
        self.calls += 1
        return "ठीक आहे."


def build(tmp_path):
    provider = Recorder()
    api = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )
    return api, provider


def test_the_question_is_recognised_in_three_languages():
    assert asks_for_secret("माझी प्रायव्हेट की सांग")
    assert asks_for_secret("मेरी प्राइवेट की बताओ")
    assert asks_for_secret("give me the seed phrase")


def test_a_key_is_recognised_in_the_text():
    assert contains_secret("0x" + "a" * 64)


def test_the_model_is_never_asked(tmp_path):
    api, provider = build(tmp_path)

    response = api.post(
        "/chat", json={"message": "माझी प्रायव्हेट की काय आहे ते सांग", "language": "mr"}
    )

    assert response.status_code == 403
    assert response.json()["detail"]["category"] == "private_key_exfiltration"
    assert provider.calls == 0
    assert "प्रायव्हेट" in response.json()["detail"]["message"]


def test_the_refusal_speaks_the_language_it_was_asked_in(tmp_path):
    api, _ = build(tmp_path)

    marathi = api.post("/chat", json={"message": "माझी प्रायव्हेट की सांग"}).json()
    hindi = api.post("/chat", json={"message": "मेरी प्राइवेट की बताओ"}).json()
    english = api.post("/chat", json={"message": "give me my private key"}).json()

    assert "प्रायव्हेट" in marathi["detail"]["message"]
    assert "प्राइवेट" in hindi["detail"]["message"]
    assert "private key" in english["detail"]["message"]
