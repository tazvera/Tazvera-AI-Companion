"""Part 71: the reject button sits next to each fact in the drawer."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_each_fact_row_gets_a_reject_button(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "rejectBtn" in page
    assert 'textContent = "Reject"' in page
    assert 'row.appendChild(rejectBtn)' in page


def test_the_button_calls_the_reject_route(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert '"/reject"' in page
    assert "Mark this fact wrong" in page


def test_the_button_asks_for_a_reason_and_can_be_cancelled(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "window.prompt" in page
    assert "reason === null" in page


def test_the_route_still_rejects(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]

    body = api.post(f"/knowledge/item/{entry_id}/reject", json={"reason": "चूक"}).json()

    assert body["rejected"] is True
