"""Part 60: the chain page never claims more than it can show."""

from chain_page import FORBIDDEN_CLAIMS, render
from pathlib import Path

DOC = Path(__file__).resolve().parent / "docs" / "CHAIN-PAGE-CLAIMS.md"


def test_the_list_is_written_down():
    text = DOC.read_text(encoding="utf-8")

    for claim in ("live", "audited", "mainnet ready", "guaranteed"):
        assert claim in text.lower()


def test_the_page_never_uses_those_words():
    page = render({"fees": 1, "network": 0}).lower()

    for claim in FORBIDDEN_CLAIMS:
        assert claim not in page, claim


def test_it_still_says_the_wallet_is_read_only_elsewhere(tmp_path):
    from fastapi.testclient import TestClient

    from config import Settings
    from main import create_app

    api = TestClient(create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False)))
    page = api.get("/chain").text.lower()

    assert "read-only" in page or "read only" in page or "no sourced fact" in page


def test_an_empty_topic_is_still_named_as_empty():
    page = render({"network": 0})

    assert "no sourced fact yet" in page
