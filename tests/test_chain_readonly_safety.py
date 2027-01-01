from datetime import datetime,timedelta,timezone
import pytest
from chain_intelligence import ChainSecurityViolationError,TazveraChainMonitor,staleness,summarize_health,validate_chain_loopback_url,validate_read_only_method

@pytest.mark.parametrize("url",["http://127.0.0.1:26657","https://localhost:443/rpc","http://[::1]:26657","http://127.0.0.2:26657"])
def test_loopback_urls_are_accepted(url):
    assert validate_chain_loopback_url(url).startswith(("http://","https://"))

@pytest.mark.parametrize("url",["https://example.com","http://192.168.1.10:26657","ftp://127.0.0.1","http://0.0.0.0:26657"])
def test_external_or_unsupported_rpc_urls_rejected(url):
    with pytest.raises(ChainSecurityViolationError): validate_chain_loopback_url(url)

def test_empty_url_uses_loopback_default():
    assert validate_chain_loopback_url("")=="http://127.0.0.1:26657"

@pytest.mark.parametrize("method",["status","health","net_info","block_height","validator_status","chain_metrics"])
def test_read_allowlist_accepts_supported_methods(method):
    assert validate_read_only_method(" "+method.upper()+" ")==method

@pytest.mark.parametrize("method",["","broadcast_tx","send","sign","private_key","transfer","consensus_vote","unknown_method","status_extra"])
def test_write_or_unknown_rpc_methods_rejected(method):
    with pytest.raises(ChainSecurityViolationError): validate_read_only_method(method)

@pytest.mark.parametrize("timeout",[0,-1,-0.1])
def test_monitor_rejects_nonpositive_timeout(timeout):
    with pytest.raises(ValueError): TazveraChainMonitor(timeout_seconds=timeout)

def test_staleness_marks_old_and_clamps_future_timestamps():
    now=datetime(2027,1,1,tzinfo=timezone.utc)
    assert staleness((now-timedelta(seconds=61)).isoformat(),now)["stale"]
    future=staleness((now+timedelta(seconds=30)).isoformat(),now)
    assert future["age_seconds"]==0 and not future["stale"]

def test_naive_timestamp_is_treated_as_utc():
    now=datetime(2027,1,1,tzinfo=timezone.utc)
    assert staleness("2026-12-31T23:59:50",now)["age_seconds"]==10

@pytest.mark.parametrize("value",["",None,"not-a-date"])
def test_unreadable_timestamp_fails_stale(value):
    result=staleness(value); assert result["stale"] and result["age_seconds"] is None

def test_healthy_summary_is_observational():
    r=summarize_health({"peer_count":8,"catching_up":False,"validator_active":True})
    assert r["healthy"] and r["alerts"]==[] and r["autonomous_action_taken"] is False

def test_health_summary_reports_all_three_warnings():
    r=summarize_health({"peer_count":0,"catching_up":True,"validator_active":False})
    assert not r["healthy"] and len(r["alerts"])==3
