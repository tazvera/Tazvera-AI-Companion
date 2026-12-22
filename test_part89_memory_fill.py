"""Part 89: the drawer says how full the memory store is."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_line_is_in_the_drawer(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'id="memFill"' in page
    assert "function loadMemFill" in page


def test_it_reads_the_capabilities_block(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "caps.memory" in page
    assert "nearly full" in page


def test_it_says_when_it_cannot_count(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "cannot be counted with this key" in page


def test_capabilities_still_has_the_numbers(tmp_path):
    body = client(tmp_path).get("/capabilities").json()

    assert "memory" in body
