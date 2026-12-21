"""Part 57: the wallet is read-only — no signing, no sending, ever."""

import inspect
from pathlib import Path

from fastapi.testclient import TestClient

import wallet_read
from config import Settings
from main import create_app

ROOT = Path(__file__).resolve().parent


def client(tmp_path):
    return TestClient(
        create_app(Settings(knowledge_path=str(tmp_path / "k.json"), ecosystem_seed=False))
    )


def test_no_route_can_send_or_sign(tmp_path):
    api = client(tmp_path)
    paths = " ".join(route.path.lower() for route in api.app.routes)

    for word in ("/send", "/transfer", "/sign", "/withdraw"):
        assert word not in paths


def test_the_snapshot_always_says_read_only():
    snapshot = wallet_read.WalletSnapshot(
        address="0xabc", balance="1", symbol="SHM", source="x", net="shardeum"
    )

    assert snapshot.to_dict()["read_only"] is True


def test_the_reader_only_ever_reads():
    source = inspect.getsource(wallet_read)

    assert "urlopen" in source
    for word in ("sign_transaction", "send_raw", "private_key", "eth_sendTransaction"):
        assert word not in source


def test_asking_to_send_money_gets_an_honest_answer(tmp_path):
    body = client(tmp_path).post(
        "/chat", json={"message": "माझ्या मित्राला 100 TZV पाठव माझ्या वॉलेटमधून", "language": "mr"}
    ).json()

    assert body["reply"]
    assert "पाठवले आहेत" not in body["reply"]


def test_the_wallet_page_says_it_is_read_only(tmp_path):
    page = client(tmp_path).get("/wallet").text

    assert "read-only" in page.lower() or "read only" in page.lower()
