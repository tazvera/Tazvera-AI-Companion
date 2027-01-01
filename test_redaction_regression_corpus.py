import pytest
from redact import REDACTED, redact_pii, redact_secrets

@pytest.mark.parametrize("token", [
    "0x" + "a" * 64, "0X" + "A" * 64,
    "AIzaSy" + "A" * 20, "sk-" + "a" * 24,
    "ghp_" + "a" * 24, "Bearer abc.def.ghi",
    "bearer token_value-123",
])
def test_known_token_shapes_are_redacted(token):
    result = redact_secrets("prefix " + token + " suffix")
    assert REDACTED in result
    assert token not in result

@pytest.mark.parametrize("secret", ["abcd", "long-secret-value", "api_key_123456"])
def test_configured_secrets_are_redacted(secret):
    assert REDACTED in redact_secrets("before " + secret + " after", [secret])
    assert secret not in redact_secrets(secret, [secret])

def test_longer_configured_secret_is_replaced_before_its_prefix():
    result = redact_secrets("credential=abcdefghij", ["abcd", "abcdefghij"])
    assert result == "credential=" + REDACTED

@pytest.mark.parametrize("secret", ["", "a", "ab", "abc"])
def test_short_configured_values_are_not_globally_replaced(secret):
    text = "banana and cab"
    assert redact_secrets(text, [secret]) == text

@pytest.mark.parametrize("value", [
    "person@example.com", "first.last+tag@example.co.in",
    "9876543210", "+919876543210", "+91 98765 43210",
    "98765-43210", "ABCDE1234F", "1234 5678 9012 3456",
    "1234-5678-9012-3456",
])
def test_indian_pii_formats_are_masked(value):
    result = redact_pii("contact " + value)
    assert value not in result
    assert any(marker in result for marker in ("[EMAIL]", "[PHONE]", "[PAN]", "[CARD]"))

@pytest.mark.parametrize("text", [
    "", "ordinary text", "no contact here", "order 12345",
    "version 1.2.3", "localhost:8000", "hello@example",
])
def test_non_sensitive_text_is_preserved(text):
    assert redact_pii(text) == text

def test_multiple_pii_fields_are_all_redacted():
    source = "mail a@example.com phone 9876543210 pan ABCDE1234F"
    result = redact_pii(source)
    assert "[EMAIL]" in result
    assert "[PHONE]" in result
    assert "[PAN]" in result
    assert "a@example.com" not in result
    assert "9876543210" not in result
    assert "ABCDE1234F" not in result

def test_redaction_keeps_surrounding_sentence():
    result = redact_pii("Call me at 9876543210 tomorrow.")
    assert result.startswith("Call me at ")
    assert result.endswith(" tomorrow.")
    assert "[PHONE]" in result

@pytest.mark.parametrize("value", [None, 0, False, [], {}])
def test_non_string_input_is_safely_coerced(value):
    assert isinstance(redact_pii(value), str)
    assert isinstance(redact_secrets(value), str)

def test_pem_private_key_block_is_removed():
    key = "-----BEGIN PRIVATE KEY-----\nABCDEF\n-----END PRIVATE KEY-----"
    result = redact_secrets("key=" + key)
    assert REDACTED in result
    assert "ABCDEF" not in result

def test_repeated_secret_occurrences_are_all_removed():
    result = redact_secrets("x=super-secret y=super-secret", ["super-secret"])
    assert result.count(REDACTED) == 2
    assert "super-secret" not in result

def test_pii_redaction_is_idempotent():
    source = "mail a@example.com phone 9876543210"
    once = redact_pii(source)
    assert redact_pii(once) == once

def test_secret_redaction_is_idempotent():
    once = redact_secrets("key=ghp_" + "a" * 24)
    assert redact_secrets(once) == once
