"""The message box takes the width; the controls sit under it."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_form_is_a_column(tmp_path):
    text = page(tmp_path)

    assert "form { display: flex; flex-direction: column;" in text


def test_the_box_stretches(tmp_path):
    text = page(tmp_path)

    assert "align-items: stretch" in text


def test_the_controls_keep_their_row(tmp_path):
    text = page(tmp_path)

    assert 'class="row"' in text
