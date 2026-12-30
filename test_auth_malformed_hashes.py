"""Malformed persisted password hashes must fail closed without crashing."""

import base64
import pytest
from auth import AuthError, hash_password, verify_password

PASSWORD = "correct horse battery staple"
VALID = hash_password(PASSWORD, salt=b"0123456789abcdef")


@pytest.mark.parametrize("stored", [
    "", "scrypt", "scrypt$", "scrypt$$", "bcrypt$YWJj$ZGVm",
    "unknown$YWJj$ZGVm", "scrypt$YWJj$ZGVm$extra",
    "scrypt$not-base64!$YWJj", "scrypt$YWJj$not-base64!",
    "scrypt$YWJj$", "$YWJj$ZGVm", "scrypt$YWJj",
    "scrypt$YWJj$ZGVm$",
])
def test_malformed_hashes_return_false(stored):
    assert verify_password(PASSWORD, stored) is False


@pytest.mark.parametrize("salt,digest", [
    (b"short", b"d" * 32), (b"s" * 15, b"d" * 32),
    (b"s" * 17, b"d" * 32), (b"s" * 16, b""),
    (b"s" * 16, b"d" * 31), (b"s" * 16, b"d" * 33),
    (b"", b""),
])
def test_unexpected_salt_or_digest_lengths_are_rejected(salt, digest):
    stored = "scrypt$" + base64.b64encode(salt).decode("ascii") + "$" + base64.b64encode(digest).decode("ascii")
    assert verify_password(PASSWORD, stored) is False


@pytest.mark.parametrize("password", [None, b"bytes", 123, [], {}])
def test_non_string_password_is_rejected(password):
    assert verify_password(password, VALID) is False


@pytest.mark.parametrize("stored", [None, b"scrypt$abc$def", 123, [], {}])
def test_non_string_stored_hash_is_rejected(stored):
    assert verify_password(PASSWORD, stored) is False


def test_valid_hash_accepts_the_correct_password():
    assert verify_password(PASSWORD, VALID) is True


def test_valid_hash_rejects_a_different_password():
    assert verify_password("not the password", VALID) is False


def test_hashes_with_different_salts_remain_compatible():
    first = hash_password(PASSWORD, salt=b"0123456789abcdef")
    second = hash_password(PASSWORD, salt=b"fedcba9876543210")
    assert first != second
    assert verify_password(PASSWORD, first) is True
    assert verify_password(PASSWORD, second) is True


def test_invalid_digest_length_is_rejected_before_scrypt(monkeypatch):
    import auth
    called = False

    def forbidden_scrypt(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("scrypt must not run for malformed stored hashes")

    monkeypatch.setattr(auth.hashlib, "scrypt", forbidden_scrypt)
    malformed = "scrypt$" + base64.b64encode(b"0123456789abcdef").decode("ascii") + "$" + base64.b64encode(b"x" * 4096).decode("ascii")
    assert verify_password(PASSWORD, malformed) is False
    assert called is False


def test_invalid_base64_padding_is_rejected():
    assert verify_password(PASSWORD, "scrypt$YWJj$ZGVm=") is False


def test_extra_delimiters_are_rejected():
    assert verify_password(PASSWORD, VALID + "$ignored") is False


def test_empty_password_does_not_match_a_nonempty_password_hash():
    assert verify_password("", VALID) is False


def test_hash_password_still_refuses_empty_passwords():
    with pytest.raises(AuthError):
        hash_password("")


def test_hash_password_rejects_none():
    with pytest.raises((AuthError, AttributeError, TypeError)):
        hash_password(None)


def test_whitespace_password_is_not_silently_trimmed():
    stored = hash_password(" password ", salt=b"0123456789abcdef")
    assert verify_password(" password ", stored) is True
    assert verify_password("password", stored) is False


def test_session_checker_rejects_non_string_and_oversized_cookies():
    from auth import SessionSigner

    signer = SessionSigner("a-long-enough-session-secret")
    assert signer.check(None) is None
    assert signer.check(b"not-a-cookie") is None
    assert signer.check("x" * 2049) is None
    assert signer.check(".signature") is None
    assert signer.check("body.") is None
