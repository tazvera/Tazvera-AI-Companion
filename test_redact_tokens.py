"""Regression tests for provider, platform and wallet secret scrubbing."""

import pytest

from redact import REDACTED, redact_pii, redact_secrets


def _anthropic():
    return "sk-ant-" + "api03-" + "1234567890abcdefghijklmnop"


def _openai_project():
    return "sk-proj-" + "1234567890abcdefghijklmnop"


def _github_fine_grained():
    return "github_pat_" + "11AA22BB33CC44DD55EE66FF"


def _slack_bot():
    return "xoxb-" + "123456789012" + "-" + "123456789012" + "-" + "abcdefghijklmnop"


def _slack_user():
    return "xoxp-" + "123456789012" + "-" + "123456789012" + "-" + "abcdefghijklmnop"


def _aws_key_id():
    return "AKIA" + "IOSFODNN7EXAMPLE"


def _jwt():
    return "eyJhbGciOiJIUzI1NiJ9" + "." + "eyJzdWIiOiIxMjM0NTYifQ" + "." + "signaturepayload"


TOKEN_CASES = [
    ("Gemini", "AIzaSy" + "A1B2C3D4E5F6G7H8I9J"),
    ("OpenAI legacy", "sk-" + "1234567890abcdefghijkl"),
    ("OpenAI project", _openai_project()),
    ("Anthropic", _anthropic()),
    ("GitHub classic", "ghp_" + "1234567890abcdefghijklmnop"),
    ("GitHub OAuth", "gho_" + "1234567890abcdefghijklmnop"),
    ("GitHub fine grained", _github_fine_grained()),
    ("Slack bot", _slack_bot()),
    ("Slack user", _slack_user()),
    ("Slack app", "xapp-" + "123456789012" + "-" + "abcdefghijklmnop"),
    ("AWS access key id", _aws_key_id()),
    ("GitLab", "glpat-" + "1234567890abcdefghijklmnop"),
    ("NPM", "npm_" + "1234567890abcdefghijklmnop"),
    ("JWT", _jwt()),
    ("Bearer header", "Bearer " + "abcdefghijklmnopqrstuvwxyz012345"),
    ("Wallet private key", "0x" + "a" * 64),
]


@pytest.mark.parametrize("provider,token", TOKEN_CASES)
def test_known_token_shapes_are_redacted(provider, token):
    message = f"provider={provider}; credential={token}; keep this sentence"
    scrubbed = redact_secrets(message)
    assert token not in scrubbed
    assert REDACTED in scrubbed
    assert "keep this sentence" in scrubbed


@pytest.mark.parametrize(
    "text",
    [
        "sk-ant-",
        "sk-proj-short",
        "github_pat_too_short",
        "xoxb-short",
        "AKIA123",
        "eyJhbGciOiJ9.only-two-segments",
        "this is a normal sentence about tokenization",
        "the word bearer appears in ordinary prose",
        "a public wallet address is not a private key: 0x1234",
    ],
)
def test_short_or_non_secret_lookalikes_are_not_redacted(text):
    assert redact_secrets(text) == text


def test_multiple_provider_tokens_in_one_error_are_all_removed():
    message = (
        "Gemini=" + TOKEN_CASES[0][1] + " "
        "Anthropic=" + _anthropic() + " "
        "Slack=" + _slack_bot()
    )
    scrubbed = redact_secrets(message)
    assert "AIzaSy" not in scrubbed
    assert "sk-ant-" not in scrubbed
    assert "xoxb-" not in scrubbed
    assert scrubbed.count(REDACTED) == 3


def test_configured_secret_is_redacted_even_when_its_shape_is_unknown():
    secret = "private-config-value-that-has-no-provider-prefix"
    scrubbed = redact_secrets(f"request failed: {secret}", [secret])
    assert secret not in scrubbed
    assert REDACTED in scrubbed


def test_repeated_secret_occurrences_are_all_replaced():
    secret = _anthropic()
    scrubbed = redact_secrets(f"{secret} then {secret}")
    assert secret not in scrubbed
    assert scrubbed.count(REDACTED) == 2


def test_redaction_is_idempotent():
    text = "Authorization: " + "Bearer " + "abcdefghijklmnopqrstuvwxyz012345"
    once = redact_secrets(text)
    assert redact_secrets(once) == once


def test_none_and_empty_values_are_safe():
    assert redact_secrets(None) == ""
    assert redact_secrets("") == ""
    assert redact_pii(None) == ""
    assert redact_pii("") == ""


def test_pem_private_key_block_is_removed_without_touching_surrounding_text():
    pem = (
        "-----BEGIN PRIVATE KEY-----\n"
        "MIIEvQIBADANBgkqhkiG9w0BAQEFAASC\n"
        "-----END PRIVATE KEY-----"
    )
    scrubbed = redact_secrets(f"before {pem} after")
    assert "BEGIN PRIVATE KEY" not in scrubbed
    assert "MIIEvQ" not in scrubbed
    assert scrubbed.startswith("before ")
    assert scrubbed.endswith(" after")


def test_pii_redaction_keeps_non_sensitive_context():
    scrubbed = redact_pii(
        "Contact 9876543210 or user@example.com; reference invoice 2026."
    )
    assert "[PHONE]" in scrubbed
    assert "[EMAIL]" in scrubbed
    assert "Contact" in scrubbed
    assert "reference invoice 2026" in scrubbed


def test_pii_and_secret_redaction_can_be_composed():
    original = (
        "email=user@example.com "
        "phone=9876543210 "
        "token=" + _anthropic()
    )
    scrubbed = redact_secrets(redact_pii(original))
    assert "user@example.com" not in scrubbed
    assert "9876543210" not in scrubbed
    assert _anthropic() not in scrubbed
    assert "[EMAIL]" in scrubbed
    assert "[PHONE]" in scrubbed
    assert REDACTED in scrubbed


def test_private_key_without_hex_prefix_is_not_guessed_as_a_wallet_key():
    candidate = "a" * 64
    assert redact_secrets(candidate) == candidate


def test_redaction_does_not_change_unrelated_numbers_or_urls():
    text = "retry=3 timeout=30s docs=https://example.com/api"
    assert redact_secrets(text) == text


def test_redaction_handles_secrets_embedded_in_json_like_logs():
    text = (
        '{"provider":"anthropic","headers":'
        '{"authorization":"' + "Bearer " + "abcdefghijklmnopqrstuvwxyz012345" + '"}}'
    )
    scrubbed = redact_secrets(text)
    assert "abcdefghijklmnopqrstuvwxyz012345" not in scrubbed
    assert REDACTED in scrubbed
    assert '"provider":"anthropic"' in scrubbed


def test_token_patterns_are_case_insensitive_only_where_documented():
    slack = "XOXB-" + "123456789012" + "-" + "123456789012" + "-" + "abcdefghijklmnop"
    bearer = "bEaReR " + "abcdefghijklmnopqrstuvwxyz012345"
    assert REDACTED in redact_secrets(slack)
    assert REDACTED in redact_secrets(bearer)


def test_secret_redaction_preserves_unicode_messages():
    text = "नमस्कार! API key " + _anthropic() + " लपव."
    scrubbed = redact_secrets(text)
    assert "नमस्कार!" in scrubbed
    assert "लपव." in scrubbed
    assert _anthropic() not in scrubbed


def test_known_secret_shorter_than_minimum_is_not_replaced():
    assert redact_secrets("a=abc", ["abc"]) == "a=abc"


def test_empty_secret_entries_do_not_break_redaction():
    assert redact_secrets("plain text", ["", None]) == "plain text"


def test_redacted_marker_is_stable_when_scrubbed_again():
    once = redact_secrets("token=" + TOKEN_CASES[4][1])
    assert redact_secrets(once) == once
