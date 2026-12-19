"""The ears and the mouth fail for different reasons, and say which."""

from fastapi.testclient import TestClient

from config import Settings
from local_voice import voice_status
from main import create_app


def api(**overrides) -> TestClient:
    return TestClient(
        create_app(Settings(knowledge_path="knowledge.json", **overrides))
    )


def test_voice_off_is_the_first_reason():
    class Off:
        voice_enabled = False
        voice_max_bytes = 10
        voice_max_seconds = 5

    status = voice_status(Off(), stt_present=False, tts_present=False)

    assert status["enabled"] is False
    assert status["speech_to_text"] is False
    assert any("VOICE_ENABLED" in reason for reason in status["reasons"])


def test_the_two_directions_are_reported_separately():
    class On:
        voice_enabled = True
        voice_max_bytes = 10
        voice_max_seconds = 5

    only_ears = voice_status(On(), stt_present=True, tts_present=False)

    assert only_ears["speech_to_text"] is True
    assert only_ears["text_to_speech"] is False
    assert any("piper" in reason for reason in only_ears["reasons"])
    assert not any("faster-whisper" in reason for reason in only_ears["reasons"])


def test_the_status_endpoint_answers_on_a_bare_machine():
    body = api().get("/voice/status").json()

    assert body["enabled"] is False
    assert body["speech_to_text"] is False
    assert body["text_to_speech"] is False
    assert len(body["reasons"]) == 3
    assert body["max_seconds"] > 0


def test_the_status_endpoint_reports_a_missing_backend_when_voice_is_on():
    body = api(voice_enabled=True).get("/voice/status").json()

    assert body["enabled"] is True
    assert body["speech_to_text"] is False, "faster-whisper is not installed here"
    assert any("faster-whisper" in reason for reason in body["reasons"])
