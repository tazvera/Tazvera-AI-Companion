import pytest
from chain_intelligence import ChainSecurityViolationError, validate_chain_loopback_url, validate_read_only_method

@pytest.mark.parametrize("url", [
    "http://127.0.0.1:26657", "https://127.0.0.1:443",
    "http://localhost:26657", "http://[::1]:26657",
    "127.0.0.1:26657", "http://127.2.3.4:80",
])
def test_loopback_hosts_are_accepted(url):
    assert validate_chain_loopback_url(url).startswith(("http://", "https://"))

@pytest.mark.parametrize("url", [
    "http://example.com", "https://8.8.8.8", "http://192.168.1.1",
    "http://10.0.0.1", "http://172.16.0.1", "ftp://127.0.0.1",
    "file:///etc/passwd", "http://127.0.0.1.evil.test",
    "http://user:pass@127.0.0.1", "http://[::ffff:8.8.8.8]",
])
def test_non_loopback_or_unsafe_urls_are_rejected(url):
    with pytest.raises(ChainSecurityViolationError):
        validate_chain_loopback_url(url)

@pytest.mark.parametrize("method", ["status", "health", "net_info", "block_height", "validator_status", "chain_metrics"])
def test_read_allow_list_methods_are_accepted(method):
    assert validate_read_only_method(method) == method

@pytest.mark.parametrize("method", [
    "", " ", "sign", "broadcast_tx", "send", "transfer", "private_key",
    "mnemonic", "consensus_vote", "propose", "stake", "unstake",
    "slashing", "wallet_send", "SIGN", "Broadcast",
])
def test_write_or_unknown_methods_are_rejected(method):
    with pytest.raises(ChainSecurityViolationError):
        validate_read_only_method(method)

@pytest.mark.parametrize("method", [" STATUS ", "Health", "NET_INFO", "Block_Height"])
def test_read_method_normalization_is_case_insensitive(method):
    assert validate_read_only_method(method).lower() in {"status", "health", "net_info", "block_height"}

def test_url_trailing_slash_is_normalized():
    assert validate_chain_loopback_url("http://localhost:26657/") == "http://localhost:26657"

def test_empty_url_uses_safe_local_default():
    assert validate_chain_loopback_url("") == "http://127.0.0.1:26657"

def test_public_hostname_that_resolves_to_local_is_not_trusted():
    with pytest.raises(ChainSecurityViolationError):
        validate_chain_loopback_url("http://localhost.localdomain:26657")
