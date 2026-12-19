from pathlib import Path

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

STATIC = Path(__file__).resolve().parent / "static" / "avatar"


def client() -> TestClient:
    return TestClient(create_app(Settings()))


def test_the_avatar_page_is_served():
    response = client().get("/avatar")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_the_renderer_is_served_as_javascript():
    response = client().get("/static/avatar/avatar_renderer.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_the_renderer_talks_only_to_this_api():
    body = client().get("/static/avatar/avatar_renderer.js").text

    assert '"/avatar/state"' in body
    assert '"/vision/movement"' in body


def test_nothing_is_loaded_from_the_internet():
    for name in ("index.html", "avatar_renderer.js"):
        text = (STATIC / name).read_text(encoding="utf-8")
        assert "http://" not in text
        assert "https://" not in text
        assert "cdn." not in text


def test_the_camera_is_never_started_on_its_own():
    """getUserMedia must sit inside a function, never at load time."""
    body = (STATIC / "avatar_renderer.js").read_text(encoding="utf-8")

    index = body.find("getUserMedia")
    assert index != -1
    before = body[:index]
    # the call is inside a function body, so an indent precedes it
    line_start = body.rfind("\n", 0, index) + 1
    assert body[line_start:index].startswith(" "), "getUserMedia must not run at top level"
    assert "startCamera" in before


def test_the_renderer_sends_explicit_camera_consent():
    body = (STATIC / "avatar_renderer.js").read_text(encoding="utf-8")

    assert "camera_consent" in body


def test_the_old_2d_page_now_points_at_the_one_face():
    """The 2D face is gone from the page; its route redirects."""
    response = client().get("/avatar", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/robot2050"


def test_the_page_actually_starts_the_renderer():
    """The pack shipped the renderer but never instantiated it: blank canvas."""
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "new window.TazveraAvatar.AvatarRenderer" in body
    assert "renderFrame()" in body
    assert "startAnimationLoop()" in body


def test_the_controls_are_wired_to_the_renderer():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    for control in ("persona-select", "blink-btn", "api-key-input",
                    "start-camera-btn", "stop-camera-btn"):
        assert control in body
    assert "renderer.setPersona" in body
    assert "renderer.startCamera(consentBox.checked === true)" in body
