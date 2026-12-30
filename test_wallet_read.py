"""Read-only wallet: it may look, it may not move anything."""

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from wallet_read import WalletReadUnavailable, read_balance


def api(**overrides) -> TestClient:
    return TestClient(
        create_app(Settings(knowledge_path="knowledge.json", ecosystem_seed=False, **overrides))
    )


def test_without_a_configured_endpoint_it_says_so():
    with pytest.raises(WalletReadUnavailable, match="WALLET_READ_URL"):
        read_balance("", "0xabc")


def test_without_an_address_it_says_so():
    with pytest.raises(WalletReadUnavailable, match="WALLET_ADDRESS"):
        read_balance("https://example.invalid/api", "")


def test_the_route_is_read_only_and_reports_unavailable(monkeypatch):
    response = api().get("/wallet/balance")

    assert response.status_code == 503
    assert "WALLET_READ_URL" in response.json()["detail"]


def test_a_balance_is_returned_without_any_write_path(monkeypatch):
    import wallet_read

    monkeypatch.setattr(
        wallet_read,
        "read_balance",
        lambda base, address, net="shardeum", timeout=8.0: wallet_read.WalletSnapshot(
            address=address, balance="12.5", symbol="TZV", source=base, net=net
        ),
    )
    import main as main_module

    monkeypatch.setattr(main_module, "read_balance", wallet_read.read_balance)

    body = api(wallet_read_url="https://example.invalid/api", wallet_address="0xabc").get(
        "/wallet/balance"
    ).json()

    assert body["balance"] == "12.5"
    assert body["read_only"] is True
    assert "key" not in body


def test_the_adapter_asks_for_the_network_too(monkeypatch):
    """The wallet endpoint is /api/wallet-balance?net=…&address=…."""
    import urllib.parse

    import wallet_read

    captured = {}

    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"balance": "1.5", "symbol": "BNB"}'

    def fake_urlopen(url, timeout=None):
        captured["url"] = url
        return FakeResponse()

    monkeypatch.setattr(wallet_read.urllib.request, "urlopen", fake_urlopen)

    wallet_read.read_balance("https://wallet.example/api/wallet-balance", "0xabc", "bnb")

    query = urllib.parse.parse_qs(urllib.parse.urlparse(captured["url"]).query)
    assert query["net"] == ["bnb"]
    assert query["address"] == ["0xabc"]


def test_a_second_read_uses_the_cache(monkeypatch):
    import wallet_read

    calls = {"n": 0}

    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"balance": "2", "symbol": "BNB"}'

    def fake_urlopen(url, timeout=None):
        calls["n"] += 1
        return FakeResponse()

    monkeypatch.setattr(wallet_read.urllib.request, "urlopen", fake_urlopen)
    wallet_read._CACHE.clear()

    first = wallet_read.read_balance("https://w.example/api", "0xabc", "bnb")
    second = wallet_read.read_balance("https://w.example/api", "0xabc", "bnb")

    assert calls["n"] == 1
    assert first.balance == second.balance
    assert second.fetched_at, "the snapshot says when it was read"


def test_the_wallet_page_shows_one_number_and_no_send():
    body = api().get("/wallet").text

    assert "Wallet · read only" in body
    assert 'fetch("/wallet/balance"' in body
    assert "send" not in body.lower().replace("nothing can be sent", "")


def test_the_wiring_is_written_down():
    from pathlib import Path

    doc = (Path(__file__).resolve().parent / "docs" / "WALLET.md").read_text(encoding="utf-8")

    for setting in ("WALLET_READ_URL", "WALLET_ADDRESS", "WALLET_NET"):
        assert setting in doc
    assert "RPC_BNB" in doc
    assert "read-only" in doc


def test_wallet_read_rejects_invalid_timeout_before_network_access(monkeypatch):
    import wallet_read
    from wallet_read import WalletReadUnavailable, read_balance

    def forbidden(*args, **kwargs):
        raise AssertionError("network must not be called for an invalid timeout")

    monkeypatch.setattr(wallet_read.urllib.request, "urlopen", forbidden)
    for timeout in (0, -1, float("nan"), float("inf"), True, "5"):
        with pytest.raises(WalletReadUnavailable, match="timeout"):
            read_balance("https://wallet.example/api", "0xabc", timeout=timeout)


def test_expired_wallet_cache_entries_are_pruned(monkeypatch):
    import wallet_read

    wallet_read._CACHE.clear()
    wallet_read._CACHE[("old-url", "old-address", "old-net")] = (0.0, object())

    class FakeResponse:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self): return b'{"balance": "3", "symbol": "TZV"}'

    monkeypatch.setattr(wallet_read.urllib.request, "urlopen", lambda *a, **k: FakeResponse())
    wallet_read.read_balance("https://wallet.example/api", "0xnew")

    assert ("old-url", "old-address", "old-net") not in wallet_read._CACHE
    assert len(wallet_read._CACHE) <= wallet_read.MAX_CACHE_ENTRIES
