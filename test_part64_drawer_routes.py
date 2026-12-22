"""Part 64: the drawer shows the route list, and it is only a list."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_drawer_has_the_section(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'id="routesPanel"' in page
    assert "What this machine can do" in page


def test_the_section_loads_the_list(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "loadRoutes" in page
    assert "/routes" in page


def test_the_section_offers_no_switch(tmp_path):
    page = client(tmp_path).get("/ui").text
    start = page.index('id="routesPanel"')
    section = page[start : page.index("</details>", start)]

    assert "<button" not in section
    assert "A list, not a switch" in section
