"""Part 95: balance, facts and status in one line where a person looks."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_strip_is_at_the_top_of_the_drawer(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'id="nowStrip"' in page
    drawer = page.index('id="drawer"')
    strip = page.index('id="nowStrip"')
    # The first heading inside the drawer body, not the style rule of the same name.
    status = page.index('<h2 class="drawer__title">', drawer)
    assert drawer < strip < status, "the strip belongs above the long lists"


def test_it_shows_the_model_the_facts_and_the_balance(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "model: not connected" in page
    assert "facts" in page
    assert "/wallet/balance" in page


def test_it_loads_when_the_drawer_opens(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "loadNowStrip" in page
    # Part 96 follow-up: the loaders now sit in a list, each with its own guard.
    assert page.index("loadNowStrip") > page.index("menuBtn")


def test_the_balance_is_optional(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "the balance is optional" in page
