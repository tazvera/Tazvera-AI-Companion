import base64, json, time
import pytest
from auth import AuthError, SESSION_SECONDS, SessionSigner, hash_password, verify_password


def test_password_hash_is_salted_and_verifiable():
    a = hash_password("correct horse battery staple", salt=b"a" * 16)
    b = hash_password("correct horse battery staple", salt=b"b" * 16)
    assert a != b and verify_password("correct horse battery staple", a)
    assert not verify_password("wrong", a)


def test_empty_password_is_rejected():
    with pytest.raises(AuthError):
        hash_password("")


@pytest.mark.parametrize("stored", ["", "plain$password", "scrypt$$", "scrypt$%%%$%%%"])
def test_malformed_hash_fails_closed(stored):
    assert verify_password("candidate", stored) is False


def test_wrong_salt_and_digest_lengths_fail_closed():
    salt = base64.b64encode(b"short").decode()
    digest = base64.b64encode(b"d" * 32).decode()
    assert not verify_password("x", f"scrypt${salt}${digest}")
    salt = base64.b64encode(b"s" * 16).decode()
    digest = base64.b64encode(b"short").decode()
    assert not verify_password("x", f"scrypt${salt}${digest}")


def test_non_string_hash_inputs_fail_closed():
    assert not verify_password(None, "scrypt$a$b")
    assert not verify_password("x", None)


def test_signer_rejects_short_secret():
    with pytest.raises(AuthError):
        SessionSigner("short")


def test_session_round_trip_has_fixed_expiry():
    now = int(time.time())
    signer = SessionSigner("a-session-secret-long-enough")
    session = signer.check(signer.issue(now=now))
    assert session is not None
    assert session.issued_at == now
    assert session.expires_at == now + SESSION_SECONDS


def test_tampered_signature_is_rejected():
    signer = SessionSigner("a-session-secret-long-enough")
    body, sig = signer.issue(now=2000).split(".")
    changed = ("0" if sig[0] != "0" else "1") + sig[1:]
    assert signer.check(body + "." + changed) is None


@pytest.mark.parametrize("token", ["", ".", "x", "x.y.z", None])
def test_malformed_cookie_is_rejected(token):
    assert SessionSigner("a-session-secret-long-enough").check(token) is None


def test_oversized_cookie_is_rejected():
    assert SessionSigner("a-session-secret-long-enough").check("x" * 2049) is None


def test_signed_non_object_payload_is_rejected():
    signer = SessionSigner("a-session-secret-long-enough")
    body = base64.urlsafe_b64encode(json.dumps([]).encode()).decode()
    assert signer.check(body + "." + signer._sign(body)) is None
