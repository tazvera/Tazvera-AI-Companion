"""The message box gets room, and is not clipped by the bottom of the screen."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_box_is_two_rows_tall(tmp_path):
    text = page(tmp_path)

    assert 'id="m"' in text
    assert 'rows="2"' in text


def test_the_box_has_a_minimum_height(tmp_path):
    text = page(tmp_path)

    assert "#m { min-height: 68px" in text


def test_the_composer_is_not_flush_against_the_edge(tmp_path):
    text = page(tmp_path)

    assert "env(safe-area-inset-bottom)" in text


def test_it_can_grow_but_not_take_the_whole_screen(tmp_path):
    text = page(tmp_path)

    assert "max-height: 40vh" in text
