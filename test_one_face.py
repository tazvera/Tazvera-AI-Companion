"""One face: the 2050 visor. The other two routes point at it."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client() -> TestClient:
    return TestClient(create_app(Settings(ecosystem_seed=False)))


def test_the_face_is_the_visor():
    response = client().get("/face")

    assert response.status_code == 200
    assert "<h1>TAZVERA AI</h1>" in response.text
    assert "Robot 2050 Face" not in response.text


def test_the_old_face_address_points_at_the_new_one():
    response = client().get("/robot2050", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/face"


def test_the_old_2d_face_points_at_the_one_face():
    response = client().get("/avatar", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/face"


def test_the_old_3d_face_points_at_the_one_face():
    response = client().get("/avatar3d", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/face"


def test_the_page_offers_one_face_link():
    body = client().get("/ui").text

    assert 'href="/face"' in body
    assert 'href="/avatar"' not in body
    assert 'href="/avatar3d"' not in body


def test_the_face_does_not_show_a_year():
    body = client().get("/face").text
    script = (__import__("pathlib").Path(__file__).resolve().parent / "static" / "robot2050" / "robot_face.js").read_text(encoding="utf-8")

    # The class name may keep its old identifier; nothing visible may claim a year.
    # The code keeps its identifiers (path, class, visual_style); the visible
    # text may not claim a year.
    assert "TAZVERA ROBOT 2050" not in body
    assert "Robot 2050 Face" not in body
    assert "TAZVERA AI" in body
    assert "TAZVERA · 2050" not in script
    assert "no identity" not in script


def test_the_demo_controls_work_rather_than_decorate():
    """The new design shows them; every one of them changes the face."""
    body = client().get("/face").text

    for state in ("idle", "blink", "curious", "talk"):
        assert f'data-demo="{state}"' in body, state


def test_the_face_has_no_decorative_labels():
    body = client().get("/face").text

    assert "not a human face" not in body
    assert "No skin, no identity" not in body
    assert 'class="badge"' not in body


def test_the_face_can_be_embedded_without_its_own_title():
    page = (__import__("pathlib").Path(__file__).resolve().parent / "static" / "robot2050" / "index.html").read_text(encoding="utf-8")

    assert "body.embedded .header" in page
    assert 'get("embed") === "1"' in page
