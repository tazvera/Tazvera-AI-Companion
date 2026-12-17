import base64
import io
import wave

import pytest
from fastapi.testclient import TestClient

from config import Settings
from lip_sync import MOUTH_OPEN, viseme_for, visemes_from_wav
from main import create_app


def wav(seconds: float = 0.4, rate: int = 8000, amplitude: int = 12000,
        channels: int = 1) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        frames = bytearray()
        for index in range(int(rate * seconds)):
            value = amplitude if index % 2 else -amplitude
            sample = int(value).to_bytes(2, "little", signed=True)
            for _ in range(channels):
                frames += sample
        handle.writeframes(bytes(frames))
    return buffer.getvalue()


def client() -> TestClient:
    return TestClient(create_app(Settings()))


# --- the shape chooser -----------------------------------------------------


def test_silence_keeps_the_mouth_shut():
    assert viseme_for(0.0) == "rest"
    assert viseme_for(0.03) == "rest"


def test_loud_dull_sound_opens_wide():
    assert viseme_for(0.9, brightness=0.1) == "A"


def test_loud_bright_sound_is_an_o():
    assert viseme_for(0.6, brightness=0.2) == "O"


def test_quiet_bright_sound_is_narrow():
    assert viseme_for(0.3, brightness=0.8) == "I"
    assert viseme_for(0.3, brightness=0.4) == "E"


@pytest.mark.parametrize("level", [-5, 0.5, 99])
def test_absurd_levels_are_clamped(level):
    assert viseme_for(level) in MOUTH_OPEN


# --- the timeline ----------------------------------------------------------


def test_a_clip_becomes_a_timeline():
    frames = visemes_from_wav(wav(seconds=0.4), frames_per_second=25)

    assert len(frames) == 10
    assert all(frame.viseme in MOUTH_OPEN for frame in frames)
    assert frames[0].time_ms == 0


def test_the_mouth_open_value_follows_the_shape():
    frames = visemes_from_wav(wav())

    assert all(frame.mouth_open == MOUTH_OPEN[frame.viseme] for frame in frames)


def test_silence_gives_a_rest_timeline():
    frames = visemes_from_wav(wav(amplitude=0))

    assert frames and all(frame.viseme == "rest" for frame in frames)


def test_stereo_is_reduced_to_one_channel():
    frames = visemes_from_wav(wav(channels=2))

    assert frames, "stereo audio must still produce a timeline"


def test_an_empty_clip_is_an_empty_timeline():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(8000)
    assert visemes_from_wav(buffer.getvalue()) == []


def test_eight_bit_audio_is_refused():
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(1)
        handle.setframerate(8000)
        handle.writeframes(b"\x80" * 800)
    with pytest.raises(ValueError):
        visemes_from_wav(buffer.getvalue())


# --- endpoint --------------------------------------------------------------


def test_the_endpoint_returns_a_timeline():
    body = client().post(
        "/avatar/visemes",
        json={"audio_base64": base64.b64encode(wav()).decode("ascii")},
    ).json()

    assert body["frame_count"] == 10
    assert body["stored"] is False
    assert body["frames"][0]["viseme"] in MOUTH_OPEN


def test_the_endpoint_rejects_bad_base64():
    response = client().post("/avatar/visemes", json={"audio_base64": "!!!"})

    assert response.status_code == 422


def test_the_endpoint_rejects_a_non_wav():
    response = client().post(
        "/avatar/visemes",
        json={"audio_base64": base64.b64encode(b"not a wav file").decode("ascii")},
    )

    assert response.status_code == 422
    assert "readable WAV" in response.json()["detail"]


@pytest.mark.parametrize("fps", [1, 100])
def test_the_frame_rate_is_bounded(fps):
    response = client().post(
        "/avatar/visemes",
        json={"audio_base64": base64.b64encode(wav()).decode("ascii"),
              "frames_per_second": fps},
    )

    assert response.status_code == 422


def test_the_endpoint_respects_the_client_key():
    locked = TestClient(create_app(Settings(client_api_key="s3cret")))

    response = locked.post(
        "/avatar/visemes",
        json={"audio_base64": base64.b64encode(wav()).decode("ascii")},
    )

    assert response.status_code == 401
