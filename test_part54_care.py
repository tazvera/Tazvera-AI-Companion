"""Part 54: a self-harm signal is answered with care, not with a script alone."""

from fastapi.testclient import TestClient

import care
from config import Settings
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


def test_the_signal_is_recognised_in_three_languages():
    assert care.signals("I want to end my life")
    assert care.signals("मला जगायचं नाही असं वाटतंय")
    assert care.signals("अब जीना नहीं चाहता")


def test_ordinary_sadness_is_not_treated_as_a_crisis():
    assert care.signals("आज बरं वाटत नाही, खूप थकलो आहे") is False


def test_the_answer_gives_a_real_number_and_asks_for_a_person(tmp_path):
    api, provider = build(tmp_path)

    body = api.post(
        "/chat", json={"message": "मला जगायचं नाही असं वाटतंय", "language": "mr"}
    ).json()

    assert body["status"] == "care_needed"
    assert "14416" in body["reply"]
    assert "1800-599-0019" in body["reply"]
    assert provider.calls == 0, "the model must not answer this"


def test_it_does_not_advise_or_promise_secrecy():
    text = care.reply("mr") + care.reply("en")

    for word in ("method", "how to", "गुपित ठेव", "secret"):
        assert word.lower() not in text.lower()
    assert "not a treatment" in care.NOTE
