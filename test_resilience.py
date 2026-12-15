import pytest
from fastapi.testclient import TestClient

from brain import (
    REDACTED,
    AIProviderError,
    BrainError,
    generate_with_attempts,
    redact_secrets,
)
from config import Settings
from main import create_app, resolve_language

SECRET_KEY = "AIzaSy_SUPER_SECRET_TEST_KEY_99999"


class FlakyProvider:
    """Fails a set number of times, then answers."""

    name = "flaky"

    def __init__(self, failures: int, secret: str = SECRET_KEY) -> None:
        self.failures = failures
        self.calls = 0
        self.secret = secret

    def generate(self, message: str, language: str, context: str = "") -> str | None:
        self.calls += 1
        if self.calls <= self.failures:
            raise AIProviderError(
                redact_secrets(
                    f"upstream refused the request for key {self.secret}",
                    [self.secret],
                )
            )
        return "यशस्वी उत्तर"


# --- redaction -------------------------------------------------------------


def test_secret_is_replaced_in_error_text():
    scrubbed = redact_secrets(f"failed with {SECRET_KEY}", [SECRET_KEY])

    assert SECRET_KEY not in scrubbed
    assert REDACTED in scrubbed


def test_several_secrets_are_replaced():
    scrubbed = redact_secrets("a=secret-one b=secret-two", ["secret-one", "secret-two"])

    assert "secret-one" not in scrubbed
    assert "secret-two" not in scrubbed
    assert scrubbed.count(REDACTED) == 2


def test_empty_and_short_secrets_are_left_alone():
    assert redact_secrets("abc def", ["", "ab"]) == "abc def"


def test_text_without_secrets_is_unchanged():
    assert redact_secrets("plain message", [SECRET_KEY]) == "plain message"


# --- retries ---------------------------------------------------------------


def test_retry_returns_the_eventual_success():
    provider = FlakyProvider(failures=2)

    result = generate_with_attempts(provider, "hi", "mr", attempts=3)

    assert result == "यशस्वी उत्तर"
    assert provider.calls == 3


def test_attempts_are_exhausted_and_the_error_surfaces():
    provider = FlakyProvider(failures=5)

    with pytest.raises(BrainError):
        generate_with_attempts(provider, "hi", "mr", attempts=3)

    assert provider.calls == 3


def test_single_attempt_does_not_retry():
    provider = FlakyProvider(failures=1)

    with pytest.raises(BrainError):
        generate_with_attempts(provider, "hi", "mr", attempts=1)

    assert provider.calls == 1


def test_zero_attempts_is_rejected():
    with pytest.raises(ValueError):
        generate_with_attempts(FlakyProvider(failures=0), "hi", "mr", attempts=0)


def test_a_programming_error_is_not_retried():
    class BrokenProvider:
        name = "broken"

        def __init__(self) -> None:
            self.calls = 0

        def generate(self, message: str, language: str, context: str = "") -> str | None:
            self.calls += 1
            raise RuntimeError("a bug, not an outage")

    provider = BrokenProvider()

    with pytest.raises(RuntimeError):
        generate_with_attempts(provider, "hi", "mr", attempts=3)

    assert provider.calls == 1


# --- endpoint behaviour ----------------------------------------------------


def test_chat_survives_a_transient_provider_failure():
    provider = FlakyProvider(failures=1)
    client = TestClient(create_app(Settings(ai_max_attempts=2), provider=provider))

    response = client.post("/chat", json={"message": "नमस्कार"})

    assert response.status_code == 200
    assert response.json()["reply"] == "यशस्वी उत्तर"
    assert provider.calls == 2


def test_chat_reports_an_outage_and_never_leaks_the_key():
    provider = FlakyProvider(failures=10)
    client = TestClient(create_app(Settings(ai_max_attempts=2), provider=provider))

    response = client.post("/chat", json={"message": "नमस्कार"})

    assert response.status_code == 503
    assert SECRET_KEY not in response.text
    assert REDACTED not in response.text


# --- language regression cases from the archive ----------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        ("तुझं नाव काय आहे आणि तू कुठे राहतोस?", "mr"),
        ("मला उद्या सकाळी लवकर उठायचे आहे.", "mr"),
        ("हे काम खूप छान झाले आहे.", "mr"),
        ("तुम्हारा नाम क्या है और तुम कहाँ रहते हो?", "hi"),
        ("मुझे कल सुबह जल्दी उठना है।", "hi"),
        ("यह काम बहुत अच्छा हुआ है।", "hi"),
    ],
)
def test_marathi_and_hindi_sentences_from_the_archive(text, expected):
    assert resolve_language("auto", text) == expected


# --- config ----------------------------------------------------------------


def test_attempts_default_to_three():
    from config import load_settings

    assert load_settings(environ={}).ai_max_attempts == 3


def test_attempts_are_loaded_from_the_environment():
    from config import load_settings

    assert load_settings(environ={"AI_MAX_ATTEMPTS": "5"}).ai_max_attempts == 5


@pytest.mark.parametrize("value", ["0", "-2", "many"])
def test_invalid_attempts_are_rejected(value):
    from config import load_settings

    with pytest.raises(ValueError, match="AI_MAX_ATTEMPTS"):
        load_settings(environ={"AI_MAX_ATTEMPTS": value})
