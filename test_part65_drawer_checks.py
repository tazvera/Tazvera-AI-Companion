"""Part 65: the drawer shows the checks that fired, and clears them."""

from fastapi.testclient import TestClient

import checks_log
from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_section_is_in_the_drawer(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'id="checksPanel"' in page
    assert "Checks that fired" in page
    assert 'id="checksClear"' in page


def test_the_clear_button_calls_the_route(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "/selfcheck/checks" in page
    assert 'method: "DELETE"' in page


def test_the_section_says_only_the_kind_is_kept(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "never the words" in page


def test_clearing_from_the_route_empties_the_counts(tmp_path):
    checks_log.reset()
    checks_log.record(["Answer is too thin for a detailed question."])
    api = client(tmp_path)

    api.delete("/selfcheck/checks")

    assert checks_log.counts() == {}
