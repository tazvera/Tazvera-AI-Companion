"""Part 72: rejected facts stay visible, greyed, with the reason."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_the_style_exists(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert ".mem.rejected" in page
    assert "opacity" in page


def test_the_row_is_marked_and_explains_itself(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert 'entry.rejected ? "mem rejected" : "mem"' in page
    assert "rejected" in page
    assert "rejected_reason" in page


def test_a_rejected_fact_keeps_its_place_in_the_list(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    entry_id = api.get("/knowledge").json()["entries"][0]["id"]
    api.post(f"/knowledge/item/{entry_id}/reject", json={"reason": "चूक"})

    entries = api.get("/knowledge").json()["entries"]

    assert len(entries) == 1
    assert entries[0]["rejected"] is True
    assert entries[0]["rejected_reason"] == "चूक"


def test_a_rejected_fact_has_no_reject_button(tmp_path):
    page = client(tmp_path).get("/ui").text

    assert "if (!entry.rejected) { row.appendChild(rejectBtn); }" in page
