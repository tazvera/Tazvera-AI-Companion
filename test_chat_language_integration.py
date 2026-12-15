"""Phase 5: Universal Language Engine fully wired into /chat."""

from fastapi.testclient import TestClient

from main import create_app
from config import Settings


def client():
    return TestClient(create_app(Settings()))


def test_chat_exposes_language_detection_metadata():
    """When language=auto, response includes detection confidence and flags."""
    r = client().post("/chat", json={"message": "Hello, how are you?", "language": "auto"})
    assert r.status_code == 200
    body = r.json()
    assert body["language"] == "en"
    assert "language_confidence" in body
    assert isinstance(body["language_confidence"], float)
    assert body["language_confidence"] >= 0.0
    assert "requires_language_confirmation" in body
    assert body["requires_language_confirmation"] is False
    assert body.get("is_code_mixed") is False


def test_chat_explicit_language_still_wins():
    r = client().post(
        "/chat",
        json={"message": "नमस्कार", "language": "hi"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["language"] == "hi"
    # Explicit user choice should not force confirmation
    assert body["requires_language_confirmation"] is False


def test_chat_marathi_message_resolves_to_mr():
    r = client().post(
        "/chat",
        json={"message": "नमस्कार, तुम्ही कसे आहात?", "language": "auto"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["language"] in {"mr", "hi"}  # Devanagari can be ambiguous
    assert "language_confidence" in body


def test_chat_low_confidence_triggers_confirmation_flag():
    """Very short or ambiguous text should surface confirmation when the engine asks for it."""
    r = client().post(
        "/chat",
        json={"message": "ok", "language": "auto"},
    )
    assert r.status_code == 200
    body = r.json()
    # Either confident English or needs confirmation — both honest
    assert "requires_language_confirmation" in body
    assert "language_confidence" in body
    if body["requires_language_confirmation"]:
        assert body.get("confirmation_prompt") or "confirm" in body["reply"].lower() or body["status"] == "language_confirmation_needed"


def test_chat_response_model_includes_new_fields():
    r = client().post("/chat", json={"message": "test", "language": "en"})
    body = r.json()
    for key in (
        "language",
        "language_confidence",
        "requires_language_confirmation",
        "is_code_mixed",
    ):
        assert key in body


# --- unsupported reply languages must confirm (Phase 5 fix) ---------------


def test_gujarati_triggers_confirmation_even_at_high_confidence():
    """Gujarati is detected but not a reply language → confirmation required."""
    # Common Gujarati greeting; engine should detect "gu"
    r = client().post(
        "/chat",
        json={"message": "નમસ્તે, તમે કેમ છો?", "language": "auto"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "language_confirmation_needed"
    assert body["requires_language_confirmation"] is True
    assert body["detected_primary_language"] not in {"en", "hi", "mr"} or (
        body["detected_primary_language"] == "gu"
    )
    # Must not silently answer in English under brain_not_connected/ok
    assert body["status"] != "brain_not_connected"
    assert body["status"] != "ok"


def test_tamil_triggers_confirmation():
    r = client().post(
        "/chat",
        json={"message": "வணக்கம், நீங்கள் எப்படி இருக்கிறீர்கள்?", "language": "auto"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "language_confirmation_needed"
    assert body["requires_language_confirmation"] is True


def test_bengali_triggers_confirmation():
    r = client().post(
        "/chat",
        json={"message": "নমস্কার, আপনি কেমন আছেন?", "language": "auto"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "language_confirmation_needed"
    assert body["requires_language_confirmation"] is True


def test_explicit_language_overrides_unsupported_detection():
    """User explicitly chose English; even Gujarati text must not force confirmation."""
    r = client().post(
        "/chat",
        json={"message": "નમસ્તે", "language": "en"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["language"] == "en"
    assert body["requires_language_confirmation"] is False
    assert body["status"] in {"brain_not_connected", "ok"}


def test_clear_marathi_does_not_force_confirmation():
    r = client().post(
        "/chat",
        json={"message": "नमस्कार, तुम्ही कसे आहात? मला मदत हवी आहे.", "language": "auto"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["language"] == "mr"
    assert body["requires_language_confirmation"] is False
    assert body["status"] in {"brain_not_connected", "ok"}


def test_clear_english_does_not_force_confirmation():
    r = client().post(
        "/chat",
        json={
            "message": "Hello, how are you today? I need help with my account.",
            "language": "auto",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["language"] == "en"
    assert body["requires_language_confirmation"] is False
    assert body["status"] in {"brain_not_connected", "ok"}
