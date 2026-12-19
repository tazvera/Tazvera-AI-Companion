from pathlib import Path

from fastapi.testclient import TestClient

from config import Settings
from main import create_app

STATIC = Path(__file__).resolve().parent / "static" / "avatar3d"


def client() -> TestClient:
    return TestClient(create_app(Settings()))


def test_the_page_is_served():
    response = client().get("/avatar3d")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_the_engine_is_served_as_javascript():
    response = client().get("/static/avatar3d/avatar_3d_engine.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_nothing_comes_from_the_internet():
    for name in ("index.html", "avatar_3d_engine.js"):
        text = (STATIC / name).read_text(encoding="utf-8")
        assert "http://" not in text
        assert "https://" not in text
        assert "cdn." not in text
        assert "unpkg" not in text and "jsdelivr" not in text


def test_there_is_no_three_js_dependency():
    body = (STATIC / "avatar_3d_engine.js").read_text(encoding="utf-8")

    assert "THREE" not in body


def test_nothing_is_written_to_browser_storage():
    body = (STATIC / "avatar_3d_engine.js").read_text(encoding="utf-8")

    assert "localStorage" not in body
    assert "sessionStorage" not in body


def test_the_engine_is_started_and_draws():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "new window.Tazvera3DAvatar.Tazvera3DAvatarEngine" in body
    assert "engine.startLoop()" in body


def test_the_camera_needs_the_consent_box():
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "engine.startCamera(consent.checked === true)" in body


def test_it_talks_only_to_this_api():
    body = (STATIC / "avatar_3d_engine.js").read_text(encoding="utf-8")

    assert '"/avatar/state"' in body
    assert '"/vision/movement"' in body


def test_the_old_3d_page_now_points_at_the_one_face():
    """There is one face; the 3D head is kept only as a redirect."""
    response = client().get("/avatar3d", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/robot2050"
