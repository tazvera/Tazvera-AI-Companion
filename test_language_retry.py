from fastapi.testclient import TestClient

from config import Settings
from main import create_app

MARATHI_QUESTION = "तू कोण आहेस आणि तुझं नाव काय आहे?"
HINDI_ANSWER = "मैं आपका सहायक हूं और आपकी मदद करता हूं, आप कैसे हैं भाई।"
MARATHI_ANSWER = "मी तुझा सोबती आहे आणि माझं नाव ताजवेरा आहे, तू कसा आहेस भाई?"


class StubbornProvider:
    """Always answers in Hindi, whatever it is asked."""

    name = "stubborn"

    def generate(self, message, language, context=""):
        return HINDI_ANSWER


class CorrectableProvider:
    """Answers in Hindi first, then obeys the correction."""

    name = "correctable"

    def __init__(self):
        self.calls = []

    def generate(self, message, language, context=""):
        self.calls.append(context)
        if "Correction" in context:
            return MARATHI_ANSWER
        return HINDI_ANSWER


def client(provider) -> TestClient:
    return TestClient(create_app(Settings(), provider=provider))


def test_a_wrong_language_reply_is_labelled_not_hidden():
    body = client(StubbornProvider()).post(
        "/chat", json={"message": MARATHI_QUESTION, "language": "mr"}
    ).json()

    assert body["status"] == "ok"
    assert body["reply"]
    assert body["language_mismatch"] is True


def test_one_correction_is_enough_when_the_model_listens():
    provider = CorrectableProvider()
    body = client(provider).post(
        "/chat", json={"message": MARATHI_QUESTION, "language": "mr"}
    ).json()

    assert body["language_mismatch"] is False
    assert body["reply"] == MARATHI_ANSWER
    assert any("Correction" in context for context in provider.calls)


def test_a_short_reply_is_not_judged():
    """A one-word answer carries too little signal to call a mismatch."""

    class Terse:
        name = "terse"

        def generate(self, message, language, context=""):
            return "हो"

    body = client(Terse()).post(
        "/chat", json={"message": MARATHI_QUESTION, "language": "mr"}
    ).json()

    assert body["language_mismatch"] is False


def test_the_right_language_is_never_retried():
    class Marathi:
        name = "marathi"

        def __init__(self):
            self.calls = 0

        def generate(self, message, language, context=""):
            self.calls += 1
            return MARATHI_ANSWER

    provider = Marathi()
    body = client(provider).post(
        "/chat", json={"message": MARATHI_QUESTION, "language": "mr"}
    ).json()

    assert body["language_mismatch"] is False
    assert provider.calls == 1, "a correct answer must not be asked for twice"


def test_a_runaway_answer_is_bounded():
    class Runaway:
        name = "runaway"

        def generate(self, message, language, context=""):
            return "मी तयार आहे. " * 2000

    body = client(Runaway()).post(
        "/chat", json={"message": MARATHI_QUESTION, "language": "mr"}
    ).json()

    assert len(body["reply"]) <= 8001
    assert body["reply"].endswith("…")
