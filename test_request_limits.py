import base64
import io
import wave

from fastapi.testclient import TestClient

from config import Settings
from local_vision import LocalVisionAnalyzer, PostureCue
from local_voice import LocalVoiceEngine
from main import create_app
from vision_cues import FacialLandmarksObservation, LocalVisionEngine


def wav_bytes(seconds: float = 0.5, rate: int = 8000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * int(rate * seconds))
    return buffer.getvalue()


def vision_analyzer() -> LocalVisionAnalyzer:
    return LocalVisionAnalyzer(detector_callable=lambda frame: (1, 0.5, PostureCue.UNKNOWN))


def voice_engine() -> LocalVoiceEngine:
    return LocalVoiceEngine(
        stt_callable=lambda audio, lang: ("hello", "en", 0.9),
        tts_callable=lambda text, lang: b"RIFFfake",
    )


def movement_engine() -> LocalVisionEngine:
    return LocalVisionEngine(
        landmark_detector=lambda frame: FacialLandmarksObservation(
            face_detected=True, face_count=1, detection_confidence=0.5
        )
    )


def app(**settings):
    defaults = {"vision_enabled": True, "voice_enabled": True}
    defaults.update(settings)
    return create_app(
        Settings(**defaults),
        vision=vision_analyzer(),
        voice=voice_engine(),
        movement=movement_engine(),
    )


# --- per-route body caps ---------------------------------------------------


def test_chat_keeps_the_small_default_cap():
    client = TestClient(app(max_request_bytes=1_000))

    response = client.post("/chat", json={"message": "a" * 5_000})

    assert response.status_code == 413


def test_vision_allows_its_own_larger_cap():
    client = TestClient(app(max_request_bytes=1_000, vision_max_bytes=500_000))

    response = client.post(
        "/vision/analyze",
        json={
            "frame_base64": base64.b64encode(b"x" * 5_000).decode("ascii"),
            "camera_consent": True,
        },
    )

    assert response.status_code == 200


def test_vision_still_rejects_a_body_over_its_cap():
    client = TestClient(app(max_request_bytes=1_000, vision_max_bytes=2_000))

    response = client.post(
        "/vision/analyze",
        json={
            "frame_base64": base64.b64encode(b"x" * 50_000).decode("ascii"),
            "camera_consent": True,
        },
    )

    assert response.status_code == 413


def test_voice_allows_its_own_larger_cap():
    client = TestClient(app(max_request_bytes=1_000, voice_max_bytes=500_000))

    response = client.post(
        "/voice/transcribe",
        json={
            "audio_base64": base64.b64encode(wav_bytes()).decode("ascii"),
            "microphone_consent": True,
        },
    )

    assert response.status_code == 200


def test_voice_still_rejects_a_body_over_its_cap():
    client = TestClient(app(max_request_bytes=1_000, voice_max_bytes=2_000))

    response = client.post(
        "/voice/transcribe",
        json={
            "audio_base64": base64.b64encode(wav_bytes(seconds=2)).decode("ascii"),
            "microphone_consent": True,
        },
    )

    assert response.status_code == 413


# --- per-route rate limiting ----------------------------------------------


def test_vision_route_is_rate_limited():
    client = TestClient(app(rate_limit_requests=2))

    payload = {
        "frame_base64": base64.b64encode(b"frame").decode("ascii"),
        "camera_consent": True,
    }

    assert client.post("/vision/analyze", json=payload).status_code == 200
    assert client.post("/vision/analyze", json=payload).status_code == 200

    blocked = client.post("/vision/analyze", json=payload)

    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1


def test_voice_route_is_rate_limited():
    client = TestClient(app(rate_limit_requests=1))

    first = client.post("/voice/speak", json={"text": "hello"})
    blocked = client.post("/voice/speak", json={"text": "hello"})

    assert first.status_code == 200
    assert blocked.status_code == 429


def test_health_stays_reachable_while_a_route_is_limited():
    client = TestClient(app(rate_limit_requests=1))
    client.post("/voice/speak", json={"text": "hello"})

    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 200


# --- sequence frame cap ----------------------------------------------------


def test_a_sequence_over_the_frame_cap_is_refused():
    client = TestClient(app(vision_max_sequence_frames=2))

    response = client.post(
        "/vision/sequence",
        json={
            "frames_base64": [base64.b64encode(b"f").decode("ascii")] * 3,
            "camera_consent": True,
        },
    )

    assert response.status_code == 422
    assert "Too many frames" in response.json()["detail"]


def test_a_sequence_at_the_frame_cap_is_accepted():
    client = TestClient(app(vision_max_sequence_frames=2))

    response = client.post(
        "/vision/sequence",
        json={
            "frames_base64": [base64.b64encode(b"f").decode("ascii")] * 2,
            "camera_consent": True,
        },
    )

    assert response.status_code == 200
    assert response.json()["frames_analysed"] == 2


def test_the_frame_cap_comes_from_settings():
    app_instance = app(vision_max_sequence_frames=5)

    assert app_instance.state.settings.vision_max_sequence_frames == 5
