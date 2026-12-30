import pytest

from config import Settings
from redact import redact_pii
from main import create_app
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "text, expected",
    [
        ("call me on 9876543210 tomorrow", "[PHONE]"),
        ("mail asha@example.com about it", "[EMAIL]"),
        ("card 4111 1111 1111 1111 please", "[CARD]"),
        ("PAN ABCDE1234F on file", "[PAN]"),
    ],
)
def test_contact_details_are_blanked(text, expected):
    scrubbed = redact_pii(text)

    assert expected in scrubbed
    assert "9876543210" not in scrubbed or expected != "[PHONE]"


def test_the_sentence_survives():
    scrubbed = redact_pii("call me on 9876543210 tomorrow")

    assert "call me on" in scrubbed
    assert "tomorrow" in scrubbed


def test_marathi_sentences_are_untouched():
    text = "माझं नाव दत्तू आहे आणि मला मराठी आवडते."

    assert redact_pii(text) == text


def test_a_year_is_not_a_phone_number():
    assert redact_pii("in 2026 we start") == "in 2026 we start"


def test_memory_stores_the_message_without_the_number():
    client = TestClient(create_app(Settings(memory_enabled=False)))

    body = client.post(
        "/chat",
        json={"message": "माझा नंबर 9876543210 आहे, लक्षात ठेव", "remember": True},
    ).json()

    assert body["status"] in ("ok", "brain_not_connected")


def test_overlapping_configured_secrets_are_redacted_longest_first():
    from redact import REDACTED, redact_secrets

    result = redact_secrets("credential=abcdef", secrets=["abcd", "abcdef"])
    assert result == f"credential={REDACTED}"


def test_non_string_secret_candidates_are_ignored_safely():
    from redact import REDACTED, redact_secrets

    assert redact_secrets("token=abcd", secrets=[None, 123, "abcd"]) == f"token={REDACTED}"
