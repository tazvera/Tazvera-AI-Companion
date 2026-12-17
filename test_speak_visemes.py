import base64
import io
import wave

from fastapi.testclient import TestClient

from config import Settings
from local_voice import LocalVoiceEngine
from main import create_app


def wav(seconds: float = 0.4, rate: int = 8000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        frames = bytearray()
        for index in range(int(rate * seconds)):
            value = 12000 if index % 2 else -12000
            frames += int(value).to_bytes(2, "little", signed=True)
        handle.writeframes(bytes(frames))
    return buffer.getvalue()


def client(audio: bytes | None = None) -> TestClient:
    spoken = audio if audio is not None else wav()
    engine = LocalVoiceEngine(
        stt_callable=lambda data, lang: ("hello", "en", 0.9),
        tts_callable=lambda text, lang: spoken,
    )
    return TestClient(create_app(Settings(voice_enabled=True), voice=engine))


def test_speech_can_come_back_with_mouth_shapes():
    body = client().post(
        "/voice/speak", json={"text": "नमस्कार", "with_visemes": True}
    ).json()

    assert body["viseme_count"] == 10
    assert body["visemes"][0]["time_ms"] == 0
    assert "mouth_open" in body["visemes"][0]


def test_mouth_shapes_are_opt_in():
    body = client().post("/voice/speak", json={"text": "नमस्कार"}).json()

    assert "visemes" not in body


def test_a_broken_audio_backend_does_not_lose_the_audio():
    body = client(audio=b"not a wav").post(
        "/voice/speak", json={"text": "नमस्कार", "with_visemes": True}
    ).json()

    assert body["audio_base64"]
    assert body["visemes"] == []
    assert "readable WAV" in body["viseme_error"]
