"""One face: the 2050 visor. The other two routes point at it."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client() -> TestClient:
    return TestClient(create_app(Settings(ecosystem_seed=False)))


def test_the_face_is_the_2050_visor():
    response = client().get("/robot2050")

    assert response.status_code == 200
    assert "2050" in response.text


def test_the_old_2d_face_points_at_the_one_face():
    response = client().get("/avatar", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/robot2050"


def test_the_old_3d_face_points_at_the_one_face():
    response = client().get("/avatar3d", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/robot2050"


def test_the_page_offers_one_face_link():
    body = client().get("/ui").text

    assert 'href="/robot2050"' in body
    assert 'href="/avatar"' not in body
    assert 'href="/avatar3d"' not in body
