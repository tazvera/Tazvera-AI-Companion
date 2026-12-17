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
