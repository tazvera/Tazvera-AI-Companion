"""Part 79: the chain page counts the facts that disagree."""

from fastapi.testclient import TestClient

from chain_page import disagreements_block, render
from config import Settings
from main import create_app


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_zero_is_said_out_loud():
    assert "No two facts disagree" in disagreements_block(0)


def test_one_pair_is_counted_with_the_right_word():
    block = disagreements_block(1)

    assert "1 pair of facts" in block
    assert "neither is guessed" in block


def test_the_page_carries_the_count(tmp_path):
    api = client(tmp_path)
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 10 आहे", "source": "a @ 1"})
    api.post("/knowledge", json={"title": "fees: फी", "body": "फी 12 आहे", "source": "b @ 2"})

    page = api.get("/chain").text

    assert "pair" in page and "disagree" in page


def test_a_page_with_no_disagreement_still_renders():
    page = render({"fees": 1})

    assert "No two facts disagree" in page
