import base64
import io
import wave

import pytest
from fastapi.testclient import TestClient

import local_voice
from config import Settings
from local_voice import (
    AudioInputValidationError,
    LocalVoiceEngine,
    VoiceConsentError,
    VoiceEngineUnavailableError,
    inspect_wav_bytes,
    resolve_transcript_language,
)
from main import create_app


def wav_bytes(seconds: float = 1.0, rate: int = 8000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * int(rate * seconds))
    return buffer.getvalue()


def engine(**overrides) -> LocalVoiceEngine:
    options = {
        "stt_callable": lambda audio, lang: ("नमस्कार, मी स्थानिक आहे.", "mr", 0.91),
        "tts_callable": lambda text, lang: b"RIFFfake-wave",
    }
    options.update(overrides)
    return LocalVoiceEngine(**options)


def app_with(**overrides):
    settings = Settings(voice_enabled=True, **overrides)
    return create_app(settings, voice=engine())


# --- audio validation ------------------------------------------------------


def test_an_empty_payload_is_refused():
    with pytest.raises(AudioInputValidationError, match="empty"):
        inspect_wav_bytes(b"")


def test_an_oversized_payload_is_refused():
    with pytest.raises(AudioInputValidationError, match="byte limit"):
        inspect_wav_bytes(wav_bytes(), max_bytes=100)


def test_a_too_long_recording_is_refused():
    with pytest.raises(AudioInputValidationError, match="duration"):
        inspect_wav_bytes(wav_bytes(seconds=2), max_seconds=1)


def test_a_non_wav_payload_is_refused():
    with pytest.raises(AudioInputValidationError, match="Invalid WAV"):
        inspect_wav_bytes(b"not a wav file at all")


def test_a_valid_wav_reports_its_duration():
    assert inspect_wav_bytes(wav_bytes(seconds=1)) == pytest.approx(1.0, abs=0.01)


# --- consent ---------------------------------------------------------------


def test_transcription_requires_consent():
    with pytest.raises(VoiceConsentError):
        engine().transcribe(wav_bytes(), microphone_consent=False)


def test_consent_must_be_true_not_truthy():
    with pytest.raises(VoiceConsentError):
        engine().transcribe(wav_bytes(), microphone_consent=1)  # type: ignore[arg-type]


# --- transcription ---------------------------------------------------------


def test_transcription_returns_the_transcript_and_language():
    result = engine().transcribe(wav_bytes(), microphone_consent=True)

    assert result.transcript.startswith("नमस्कार")
    assert result.detected_language == "mr"
    assert result.confidence == 0.91
    assert result.backend == "local_stt_callable"


def test_auto_language_is_resolved_from_the_transcript():
    assert resolve_transcript_language("auto", "नमस्कार, कसे आहात?", "en") == "mr"
    assert resolve_transcript_language("auto", "hello there", "mr") == "en"


def test_an_explicit_language_wins_over_detection():
    assert resolve_transcript_language("hi", "hello there", "en") == "hi"


def test_an_unknown_backend_language_falls_back_to_english():
    assert resolve_transcript_language("auto", "1234", "xx") == "en"


def test_confidence_is_clamped():
    result = engine(
        stt_callable=lambda audio, lang: ("hello", "en", 5.0)
    ).transcribe(wav_bytes(), microphone_consent=True)

    assert result.confidence == 0.98


def test_an_empty_transcript_is_refused():
    with pytest.raises(AudioInputValidationError, match="empty transcript"):
        engine(stt_callable=lambda audio, lang: ("   ", "en", 0.9)).transcribe(
            wav_bytes(), microphone_consent=True
        )


def test_an_unsupported_language_is_refused():
    with pytest.raises(AudioInputValidationError, match="Unsupported voice language"):
        engine().transcribe(
            wav_bytes(), microphone_consent=True, preferred_language="fr"
        )


def test_a_missing_stt_backend_is_an_outage(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "faster_whisper", None)
    bare = LocalVoiceEngine(stt_callable=None)

    with pytest.raises(VoiceEngineUnavailableError, match="faster-whisper"):
        bare.transcribe(wav_bytes(), microphone_consent=True)


# --- synthesis -------------------------------------------------------------


def test_synthesis_returns_base64_audio():
    result = engine().synthesize("नमस्कार", "mr")

    assert base64.b64decode(result.audio_base64) == b"RIFFfake-wave"
    assert result.mime_type == "audio/wav"
    assert result.backend == "local_tts_callable"


def test_empty_synthesis_text_is_refused():
    with pytest.raises(AudioInputValidationError, match="empty text"):
        engine().synthesize("   ")


def test_long_synthesis_text_is_refused():
    with pytest.raises(AudioInputValidationError, match="2000"):
        engine().synthesize("a" * 2001)


def test_an_unsupported_tts_language_is_refused():
    with pytest.raises(AudioInputValidationError, match="Unsupported TTS language"):
        engine().synthesize("hello", "fr")


def test_a_missing_tts_backend_is_an_outage():
    with pytest.raises(VoiceEngineUnavailableError, match="Piper"):
        LocalVoiceEngine(tts_callable=None).synthesize("hello", "en")


# --- endpoints -------------------------------------------------------------


def test_transcribe_endpoint_returns_a_transcript():
    client = TestClient(app_with())

    response = client.post(
        "/voice/transcribe",
        json={
            "audio_base64": base64.b64encode(wav_bytes()).decode("ascii"),
            "microphone_consent": True,
        },
    )

    assert response.status_code == 200
    assert response.json()["detected_language"] == "mr"


def test_transcribe_endpoint_needs_consent():
    client = TestClient(app_with())

    response = client.post(
        "/voice/transcribe",
        json={
            "audio_base64": base64.b64encode(wav_bytes()).decode("ascii"),
            "microphone_consent": False,
        },
    )

    assert response.status_code == 403


def test_transcribe_endpoint_rejects_bad_base64():
    client = TestClient(app_with())

    response = client.post(
        "/voice/transcribe",
        json={"audio_base64": "!!!not base64!!!", "microphone_consent": True},
    )

    assert response.status_code == 422


def test_voice_endpoints_are_503_when_voice_is_disabled():
    client = TestClient(create_app(Settings(voice_enabled=False)))

    transcribe = client.post(
        "/voice/transcribe",
        json={"audio_base64": base64.b64encode(wav_bytes()).decode("ascii")},
    )
    speak = client.post("/voice/speak", json={"text": "hello"})

    assert transcribe.status_code == 503
    assert speak.status_code == 503


def test_speak_endpoint_returns_audio():
    client = TestClient(app_with())

    response = client.post("/voice/speak", json={"text": "नमस्कार", "language": "mr"})

    assert response.status_code == 200
    assert response.json()["mime_type"] == "audio/wav"


def test_voice_endpoints_respect_the_client_key():
    client = TestClient(
        create_app(Settings(voice_enabled=True, client_api_key="s3cret"), voice=engine())
    )

    assert client.post("/voice/speak", json={"text": "hi"}).status_code == 401


def test_audio_limits_come_from_settings():
    app = create_app(Settings(voice_enabled=True, voice_max_seconds=2, voice_max_bytes=1234))

    assert app.state.voice.max_duration_seconds == 2
    assert app.state.voice.max_audio_bytes == 1234


def test_a_too_long_recording_is_rejected_by_the_endpoint():
    strict = engine(max_duration_seconds=1)
    client = TestClient(create_app(Settings(voice_enabled=True), voice=strict))

    response = client.post(
        "/voice/transcribe",
        json={
            "audio_base64": base64.b64encode(wav_bytes(seconds=3)).decode("ascii"),
            "microphone_consent": True,
        },
    )

    assert response.status_code == 422
    assert "duration" in response.json()["detail"]
