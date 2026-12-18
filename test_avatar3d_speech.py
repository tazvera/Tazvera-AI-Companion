import json
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app

STATIC = Path(__file__).resolve().parent / "static" / "avatar3d"
ROOT = Path(__file__).resolve().parent


def client() -> TestClient:
    return TestClient(create_app(Settings()))


def test_the_player_is_served():
    response = client().get("/static/avatar3d/avatar_speech.js")

    assert response.status_code == 200
    assert "mouthOpenAt" in response.text


def test_the_player_is_pure():
    body = (STATIC / "avatar_speech.js").read_text(encoding="utf-8")

    assert "import " not in body


def test_the_page_has_a_speech_control():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert 'id="speech-file"' in body
    assert 'id="speech-status"' in body
    assert '"/avatar/visemes"' in body


def test_the_page_drives_the_mouth_from_the_timeline():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "mouthOpenAt(timeline" in body
    assert "requestAnimationFrame(drive)" in body


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_mouth_follows_the_timeline():
    script = """
import { mouthOpenAt, durationMs } from './static/avatar3d/avatar_speech.js';
const tl = [
  { time_ms: 0, mouth_open: 0 },
  { time_ms: 40, mouth_open: 0.9 },
  { time_ms: 80, mouth_open: 0 }
];
console.log(JSON.stringify({
  start: mouthOpenAt(tl, 0),
  peak: mouthOpenAt(tl, 40),
  middle: mouthOpenAt(tl, 60),
  after: mouthOpenAt(tl, 500),
  empty: mouthOpenAt([], 10),
  duration: durationMs(tl)
}));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True, text=True, cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)

    assert out["start"] == 0
    assert out["peak"] == 0.9
    assert out["middle"] == pytest.approx(0.45)
    assert out["after"] == 0
    assert out["empty"] == 0
    assert out["duration"] == 120


# --- live face + speech ----------------------------------------------------


def test_the_page_has_a_live_face_toggle():
    """The camera moved into the engine, which guards it with a session id."""
    page = (STATIC / "index.html").read_text(encoding="utf-8")
    engine = (STATIC / "avatar_3d_engine.js").read_text(encoding="utf-8")

    assert 'id="live-face"' in page
    assert "engine.startCamera(" in page
    assert "engine.stopCamera()" in page
    assert '"/vision/movement"' in engine
    assert '"/avatar/state"' in engine


def test_the_camera_tracks_are_stopped_when_switched_off():
    engine = (STATIC / "avatar_3d_engine.js").read_text(encoding="utf-8")

    assert "clearInterval(this._captureTimer)" in engine
    assert "_cameraSession += 1" in engine, "stopping must invalidate the session"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_speech_wins_the_mouth_and_the_camera_keeps_the_rest():
    script = """
import { mergeFaceAndSpeech } from './static/avatar3d/avatar_speech.js';
const face = { eye_gaze_x: 0.4, brow_raise: 0.3, mouth_open: 0.9, head_yaw: 0.2 };
console.log(JSON.stringify({
  speaking: mergeFaceAndSpeech(face, 0.2),
  silent: mergeFaceAndSpeech(face, undefined),
  clamped: mergeFaceAndSpeech(face, 5)
}));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        capture_output=True, text=True, cwd=str(ROOT),
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)

    assert out["speaking"]["mouth_open"] == pytest.approx(0.2)
    assert out["speaking"]["eye_gaze_x"] == pytest.approx(0.4)
    assert out["speaking"]["brow_raise"] == pytest.approx(0.3)
    assert out["silent"]["mouth_open"] == pytest.approx(0.9)
    assert out["clamped"]["mouth_open"] == 1.0


# --- speak a typed line ----------------------------------------------------


def test_the_page_can_speak_a_typed_line():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert 'id="speak-text"' in body
    assert 'id="speak-btn"' in body
    assert '"/voice/speak"' in body
    assert "with_visemes: true" in body


def test_a_missing_voice_backend_is_reported_not_hidden():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "The local voice is not available." in body


def test_the_page_sends_the_optional_key_on_its_own_calls():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "modelKeyHeaders" in body
    assert 'headers: modelKeyHeaders({ "Content-Type": "application/json" })' in body
    assert 'headers["X-Tazvera-Key"] = key' in body
