"""The controls under the message box wrap, and Send stays at the end."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def page(tmp_path) -> str:
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    ).get("/ui").text


def test_the_controls_wrap(tmp_path):
    assert "#f .row { flex-wrap: wrap" in page(tmp_path)


def test_send_sits_at_the_end(tmp_path):
    assert "#send { margin-left: auto; }" in page(tmp_path)


def test_the_key_field_can_shrink(tmp_path):
    assert "#key { flex: 1 1 140px; min-width: 0; }" in page(tmp_path)


def test_the_labels_stay_small(tmp_path):
    assert "#f .row .check { font-size: 13px" in page(tmp_path)
