"""One face: the friendly human cartoon. The other two routes point at it."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client() -> TestClient:
    return TestClient(create_app(Settings(ecosystem_seed=False)))


def test_the_face_is_the_human_one():
    response = client().get("/face")

    assert response.status_code == 200
    assert "person.glb" in response.text
    assert "tazvera-visemes" in response.text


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


def test_the_face_has_no_decorative_labels():
    body = client().get("/face").text

    assert "not a human face" not in body
    assert "No skin, no identity" not in body
    assert 'class="badge"' not in body


def test_the_face_can_be_embedded_without_its_own_title():
    page = (__import__("pathlib").Path(__file__).resolve().parent / "static" / "robot2050" / "index.html").read_text(encoding="utf-8")

    assert "body.embedded .header" in page
    assert 'get("embed") === "1"' in page
