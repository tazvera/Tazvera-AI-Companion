"""One password for one machine, and nothing stored server-side."""

import pytest
from fastapi.testclient import TestClient

from auth import AuthError, SessionSigner, hash_password, verify_password
from config import Settings
from main import create_app

PASSWORD = "ठीक-पासवर्ड-१२३"
SECRET = "a-long-enough-session-secret"


def locked_app(**overrides) -> TestClient:
    settings = Settings(
        auth_required=True,
        auth_password_hash=hash_password(PASSWORD),
        auth_session_secret=SECRET,
        knowledge_path=overrides.pop("knowledge_path", "knowledge.json"),
        **overrides,
    )
    return TestClient(create_app(settings))


# --- the primitives --------------------------------------------------------


def test_the_right_password_verifies():
    stored = hash_password(PASSWORD)

    assert verify_password(PASSWORD, stored) is True
    assert verify_password("चुकीचा", stored) is False


def test_the_same_password_hashes_differently_each_time():
    assert hash_password(PASSWORD) != hash_password(PASSWORD)


def test_a_broken_hash_is_a_refusal_not_a_crash():
    assert verify_password(PASSWORD, "not-a-hash") is False


def test_a_short_session_secret_is_refused():
    with pytest.raises(AuthError):
        SessionSigner("short")


def test_a_tampered_cookie_is_refused():
    signer = SessionSigner(SECRET)
    cookie = signer.issue()

    assert signer.check(cookie) is not None
    assert signer.check(cookie[:-1] + ("0" if cookie[-1] != "0" else "1")) is None


def test_an_expired_session_is_refused():
    signer = SessionSigner(SECRET)
    old = signer.issue(now=0)

    assert signer.check(old) is None


# --- the endpoints ---------------------------------------------------------


def test_a_wrong_password_is_refused():
    api = locked_app()

    assert api.post("/login", json={"password": "चुकीचा"}).status_code == 401


def test_the_right_password_opens_the_door():
    api = locked_app()

    response = api.post("/login", json={"password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["auth"] == "ok"
    assert "tazvera_session" in response.cookies


def test_a_protected_endpoint_needs_the_cookie():
    api = locked_app()

    assert api.post("/chat", json={"message": "नमस्कार, कसे आहात?"}).status_code == 401
    assert api.get("/knowledge").status_code == 401
    assert api.get("/export").status_code == 401


def test_after_login_the_same_call_works():
    api = locked_app()
    api.post("/login", json={"password": PASSWORD})

    assert api.get("/knowledge").status_code == 200


def test_logging_out_closes_the_door_again():
    api = locked_app()
    api.post("/login", json={"password": PASSWORD})

    api.post("/logout")

    assert api.get("/knowledge").status_code == 401


def test_the_session_endpoint_says_where_you_stand():
    api = locked_app()

    assert api.get("/session").json() == {"auth": "on", "logged_in": False}
    api.post("/login", json={"password": PASSWORD})
    assert api.get("/session").json() == {"auth": "on", "logged_in": True}


def test_with_auth_off_nothing_changes():
    api = TestClient(create_app(Settings(knowledge_path="knowledge.json")))

    assert api.get("/session").json() == {"auth": "off", "logged_in": True}
    assert api.get("/knowledge").status_code == 200


def test_turning_auth_on_without_a_password_refuses_to_start():
    with pytest.raises(RuntimeError):
        create_app(Settings(auth_required=True, auth_session_secret=SECRET))



def _signed_claims(signer: SessionSigner, claims: dict) -> str:
    import base64
    import json

    body = base64.urlsafe_b64encode(
        json.dumps(claims).encode("utf-8")
    ).decode("ascii")
    return f"{body}.{signer._sign(body)}"


def test_session_rejects_non_object_claims(monkeypatch):
    signer = SessionSigner(SECRET)
    monkeypatch.setattr("auth.time.time", lambda: 1000)

    assert signer.check(_signed_claims(signer, ["not", "an", "object"])) is None


@pytest.mark.parametrize(
    "claims",
    [
        {"iat": True, "exp": 1100},
        {"iat": 900, "exp": False},
        {"iat": "900", "exp": 1100},
        {"iat": 900, "exp": "1100"},
        {"iat": 900.0, "exp": 1100},
        {"iat": 900, "exp": 1100.0},
    ],
)
def test_session_rejects_non_integer_time_claims(monkeypatch, claims):
    signer = SessionSigner(SECRET)
    monkeypatch.setattr("auth.time.time", lambda: 1000)

    assert signer.check(_signed_claims(signer, claims)) is None


@pytest.mark.parametrize(
    "claims",
    [
        {"iat": 1000, "exp": 1000},
        {"iat": 1100, "exp": 1000},
        {"iat": 900, "exp": 900 + 12 * 60 * 60 + 1},
    ],
)
def test_session_rejects_invalid_or_overlong_lifetimes(monkeypatch, claims):
    signer = SessionSigner(SECRET)
    monkeypatch.setattr("auth.time.time", lambda: 1000)

    assert signer.check(_signed_claims(signer, claims)) is None


def test_session_rejects_issue_time_too_far_in_the_future(monkeypatch):
    signer = SessionSigner(SECRET)
    monkeypatch.setattr("auth.time.time", lambda: 1000)

    assert signer.check(_signed_claims(signer, {"iat": 1061, "exp": 2000})) is None


def test_session_accepts_valid_claims_with_small_clock_skew(monkeypatch):
    signer = SessionSigner(SECRET)
    monkeypatch.setattr("auth.time.time", lambda: 1000)

    session = signer.check(_signed_claims(signer, {"iat": 1060, "exp": 1060 + 3600}))

    assert session is not None
    assert session.issued_at == 1060
    assert session.expires_at == 4660
