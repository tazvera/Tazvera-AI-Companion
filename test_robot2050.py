from pathlib import Path

from fastapi.testclient import TestClient

from avatar import DEFAULT_VISUAL_STYLE, VISUAL_STYLES
from config import Settings
from main import create_app

STATIC = Path(__file__).resolve().parent / "static" / "robot2050"


def client() -> TestClient:
    return TestClient(create_app(Settings()))


def test_the_page_is_served():
    response = client().get("/robot2050")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_the_face_script_is_served():
    response = client().get("/static/robot2050/robot_face.js")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_nothing_comes_from_the_internet():
    for name in ("index.html", "robot_face.js"):
        text = (STATIC / name).read_text(encoding="utf-8")
        assert "http://" not in text
        assert "https://" not in text
        assert "cdn." not in text


def test_it_says_only_what_is_useful():
    """The badge that argued with nobody was removed; the useful line stays."""
    body = (STATIC / "index.html").read_text(encoding="utf-8")

    assert "Runs on this machine. Nothing leaves it." in body
    assert "not a human face" not in body
    assert "no identity" not in body


def test_it_reads_the_avatar_state_contract():
    body = (STATIC / "robot_face.js").read_text(encoding="utf-8")

    for field in ("eye_gaze_x", "eye_blink", "mouth_open", "brow_raise", "head_yaw"):
        assert field in body


def test_the_robot_is_the_default_face_and_the_glb_is_optional():
    assert DEFAULT_VISUAL_STYLE == "robot_2050"
    assert VISUAL_STYLES["robot_2050"]["renderer"] == "robot2050"
    assert "avatar3d_model" in VISUAL_STYLES


def test_the_design_note_exists():
    note = Path("docs/AVATAR-ROBOT-2050.md")

    assert note.is_file()
    assert "robot" in note.read_text(encoding="utf-8").lower()


# --- depth and detail ------------------------------------------------------


def test_the_shell_has_a_bevel_so_it_reads_as_solid():
    body = (STATIC / "robot_face.js").read_text(encoding="utf-8")

    assert "Bevel" in body
    assert "createLinearGradient(-80, -100, 60, 90)" in body


def test_the_eyes_have_a_lens_aperture_and_a_specular_dot():
    body = (STATIC / "robot_face.js").read_text(encoding="utf-8")

    assert "Aperture ring" in body
    assert "Specular dot" in body


def test_the_face_plate_carries_a_sheen():
    body = (STATIC / "robot_face.js").read_text(encoding="utf-8")

    assert "Reflection across the face plate" in body
    assert '"lighter"' in body


def test_robot_face_has_audio_clock_viseme_player():
    js = open("static/robot2050/robot_face.js", encoding="utf-8").read()
    assert "playVisemes" in js
    assert "stopVisemes" in js
    assert "_tickVisemes" in js
    html = open("static/robot2050/index.html", encoding="utf-8").read()
    assert "tazvera-visemes" in html
    assert "tazvera-audio-clock" in html


def test_robot_face_uses_the_tazvera_emerald_and_warm_accent_palette():
    face = (STATIC / "robot_face.js").read_text(encoding="utf-8")
    page = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "101, 230, 160" in face
    assert "177, 245, 205" in face
    assert "--accent: #65e6a0" in page
    assert "--accent2: #f09a52" in page
    assert "61, 255, 240" not in face
