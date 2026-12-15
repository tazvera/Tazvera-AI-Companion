import io
import json
import urllib.error

import pytest
from fastapi.testclient import TestClient

import chain_intelligence
from chain_intelligence import (
    ChainNodeUnavailableError,
    ChainSecurityViolationError,
    TazveraChainMonitor,
    summarize_health,
    validate_chain_loopback_url,
    validate_read_only_method,
)
from config import Settings, load_settings
from main import create_app


class FakeRPC:
    def __init__(self, payload, status: int = 200) -> None:
        self._buffer = io.BytesIO(json.dumps(payload).encode("utf-8"))
        self.status = status

    def read(self) -> bytes:
        return self._buffer.read()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def monitor(**overrides) -> TazveraChainMonitor:
    options = {"timeout_seconds": 5}
    options.update(overrides)
    return TazveraChainMonitor(**options)


# --- URL rules -------------------------------------------------------------


@pytest.mark.parametrize(
    "url,expected",
    [
        ("http://127.0.0.1:26657", "http://127.0.0.1:26657"),
        ("http://localhost:26657/", "http://localhost:26657"),
        ("http://[::1]:26657", "http://[::1]:26657"),
        ("", "http://127.0.0.1:26657"),
    ],
)
def test_loopback_rpc_urls_are_accepted(url, expected):
    assert validate_chain_loopback_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://rpc.shardeum.org",
        "http://8.8.8.8:26657",
        "http://192.168.0.10:26657",
        "file:///etc/passwd",
    ],
)
def test_external_rpc_urls_are_refused(url):
    with pytest.raises(ChainSecurityViolationError):
        validate_chain_loopback_url(url)


# --- method rules ----------------------------------------------------------


@pytest.mark.parametrize(
    "method",
    ["status", "health", "net_info", "block_height", "validator_status", "chain_metrics"],
)
def test_read_only_methods_are_allowed(method):
    assert validate_read_only_method(method) == method


@pytest.mark.parametrize(
    "method",
    [
        "broadcast_tx_sync",
        "send_transaction",
        "sign_message",
        "private_key_export",
        "consensus_vote",
        "stake_tokens",
        "unknown_method",
        "",
    ],
)
def test_write_or_unknown_methods_are_refused(method):
    with pytest.raises(ChainSecurityViolationError):
        validate_read_only_method(method)


def test_method_check_is_case_insensitive():
    assert validate_read_only_method("  STATUS  ") == "status"


# --- queries ---------------------------------------------------------------


def test_query_returns_read_only_payload(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        captured["url"] = request.full_url
        return FakeRPC({"result": {"node_info": {"moniker": "local"}}})

    monkeypatch.setattr(chain_intelligence.urllib.request, "urlopen", fake_urlopen)

    result = monitor().query_read_only("status")

    assert result["read_only"] is True
    assert result["method"] == "status"
    assert result["data"]["node_info"]["moniker"] == "local"
    assert captured["body"]["method"] == "status"
    assert captured["url"] == "http://127.0.0.1:26657"


def test_unreachable_node_raises(monkeypatch):
    def fake_urlopen(request, timeout=None):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(chain_intelligence.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(ChainNodeUnavailableError, match="unreachable"):
        monitor().query_read_only("status")


def test_invalid_json_raises(monkeypatch):
    class BadRPC(FakeRPC):
        def read(self) -> bytes:
            return b"not json"

    monkeypatch.setattr(
        chain_intelligence.urllib.request,
        "urlopen",
        lambda request, timeout=None: BadRPC({}),
    )

    with pytest.raises(ChainNodeUnavailableError, match="invalid JSON"):
        monitor().query_read_only("status")


def test_timeout_must_be_positive():
    with pytest.raises(ValueError):
        monitor(timeout_seconds=0)


# --- health summary --------------------------------------------------------


def test_healthy_node_has_no_alerts():
    summary = summarize_health(
        {"peer_count": 8, "catching_up": False, "validator_active": True}
    )

    assert summary["healthy"] is True
    assert summary["alerts"] == []
    assert summary["autonomous_action_taken"] is False


def test_low_peers_raise_an_alert():
    summary = summarize_health({"peer_count": 1, "validator_active": True})

    assert summary["healthy"] is False
    assert any("peer" in alert.lower() for alert in summary["alerts"])


def test_syncing_node_raises_an_alert():
    summary = summarize_health(
        {"peer_count": 4, "catching_up": True, "validator_active": True}
    )

    assert any("syncing" in alert.lower() for alert in summary["alerts"])


def test_inactive_validator_raises_an_alert():
    summary = summarize_health({"peer_count": 4, "validator_active": False})

    assert any("validator" in alert.lower() for alert in summary["alerts"])


def test_summary_never_claims_an_action():
    summary = summarize_health({"peer_count": 0, "catching_up": True})

    assert summary["autonomous_action_taken"] is False


# --- endpoint --------------------------------------------------------------


def test_chain_status_endpoint_returns_node_data(monkeypatch):
    monkeypatch.setattr(
        chain_intelligence.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeRPC({"result": {"height": "42"}}),
    )
    client = TestClient(create_app(Settings()))

    response = client.get("/chain/status")

    assert response.status_code == 200
    assert response.json()["data"]["height"] == "42"
    assert response.json()["read_only"] is True


def test_chain_status_endpoint_reports_503_when_node_is_down(monkeypatch):
    def fake_urlopen(request, timeout=None):
        raise urllib.error.URLError("refused")

    monkeypatch.setattr(chain_intelligence.urllib.request, "urlopen", fake_urlopen)
    client = TestClient(create_app(Settings()))

    response = client.get("/chain/status")

    assert response.status_code == 503
    assert response.json()["detail"] == "Local chain node is unreachable."


def test_a_non_loopback_chain_url_stops_startup():
    with pytest.raises(ChainSecurityViolationError):
        create_app(Settings(chain_rpc_url="https://rpc.shardeum.org"))


def test_chain_endpoint_respects_the_client_key():
    client = TestClient(create_app(Settings(client_api_key="s3cret")))

    assert client.get("/chain/status").status_code == 401


def test_chain_url_comes_from_the_environment():
    assert load_settings(environ={}).chain_rpc_url == "http://127.0.0.1:26657"
    assert (
        load_settings(environ={"CHAIN_RPC_URL": "http://localhost:26658"}).chain_rpc_url
        == "http://localhost:26658"
    )
