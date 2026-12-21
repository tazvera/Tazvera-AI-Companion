"""Part 8: a reply in two scripts gets one correction."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from mixed_script import is_mixed, latin_words


def test_a_half_and_half_reply_is_noticed():
    assert is_mixed("तुमची balance 12 आहे") is True


def test_a_clean_marathi_reply_is_left_alone():
    assert is_mixed("तुमची शिल्लक 12 आहे") is False


def test_a_clean_english_reply_is_left_alone():
    assert is_mixed("Your balance is 12") is False


def test_a_product_name_is_not_a_mixed_script():
    assert latin_words("Tazvera वॉलेट") == []
    assert is_mixed("Tazvera वॉलेट बघा") is False


class FixesItself:
    """Mixes the scripts once, then answers properly."""

    name = "fixer"

    def __init__(self):
        self.calls = 0

    def generate(self, message, language, context=""):
        self.calls += 1
        if "[Correction]" in context:
            return "तुमची शिल्लक बारा आहे."
        return "तुमची balance 12 आहे."


class NeverFixes:
    name = "stubborn"

    def generate(self, message, language, context=""):
        return "तुमची balance 12 आहे."


def test_the_second_answer_is_kept_when_it_is_clean(tmp_path):
    provider = FixesItself()
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=provider,
        )
    )

    body = client.post("/chat", json={"message": "माझी शिल्लक किती आहे?", "language": "mr"}).json()

    # The clean answer is kept; the app may still add its own sourced-note line.
    assert body["reply"].startswith("तुमची शिल्लक बारा आहे.")
    assert "balance" not in body["reply"]
    assert provider.calls >= 2
    assert body["notice"] is None


def test_a_reply_that_stays_mixed_is_labelled(tmp_path):
    client = TestClient(
        create_app(
            Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False),
            provider=NeverFixes(),
        )
    )

    body = client.post("/chat", json={"message": "माझी शिल्लक किती आहे?", "language": "mr"}).json()

    # One correction per turn (part 47): the language retry spends it first, so
    # the notice names that. What matters is that a notice is there at all.
    assert body["notice"], "a half-corrected answer must be labelled"
    assert (
        "mixes two scripts" in body["notice"]
        or "another language" in body["notice"]
    )
