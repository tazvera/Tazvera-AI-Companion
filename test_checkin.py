"""It may ask how you are. It may not claim to know."""

from fastapi.testclient import TestClient

from checkin import asks_for_a_checkin, line_for, note
from config import Settings
from main import create_app


def test_it_notices_when_a_checkin_is_worth_offering():
    assert asks_for_a_checkin("मी खूप दुखी आहे")
    assert asks_for_a_checkin("आज खूप थकलो")
    assert asks_for_a_checkin("I am feeling sad today")
    assert not asks_for_a_checkin("ट्रांझॅक्शन फी किती आहे?")


def test_every_line_is_a_question():
    for language in ("mr", "hi", "en"):
        assert "?" in line_for(language)


def test_the_route_refuses_to_claim_it_reads_feelings():
    body = TestClient(create_app(Settings(ecosystem_seed=False))).get("/checkin?language=mr").json()

    assert body["claims_to_read_feelings"] is False
    assert body["reads_heartbeat"] is False
    assert "cannot read a feeling" in note()


def test_the_chat_offers_the_question_when_the_words_are_low(tmp_path):
    import main as main_module

    class Provider:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "उत्तर"

    provider = Provider()
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )

    client.post("/chat", json={"message": "मी आज खूप दुखी आहे", "language": "mr"})

    assert any("[Check-in]" in context for context in provider.contexts)


def test_an_ordinary_question_gets_no_checkin(tmp_path):
    class Provider:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "उत्तर"

    provider = Provider()
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )

    client.post("/chat", json={"message": "चेनची फी किती आहे?", "language": "mr"})

    assert all("[Check-in]" not in context for context in provider.contexts)
