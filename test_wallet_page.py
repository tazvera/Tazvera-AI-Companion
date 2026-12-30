from wallet_page import WALLET_PAGE


def test_wallet_page_uses_the_shared_dark_emerald_visual_language():
    assert "--surface-raised: #12291e" in WALLET_PAGE
    assert "border-radius: var(--radius-card)" in WALLET_PAGE
    assert "prefers-reduced-motion" in WALLET_PAGE


def test_wallet_page_exposes_read_only_state_accessibly():
    assert 'aria-labelledby="wallet-title"' in WALLET_PAGE
    assert 'aria-live="polite"' in WALLET_PAGE
    assert "Wallet · read only" in WALLET_PAGE


def test_wallet_auth_error_uses_the_captured_response_status():
    assert "status: response.status" in WALLET_PAGE
    assert "result.status === 401" in WALLET_PAGE
    assert "response.status === 401" not in WALLET_PAGE
    assert "note.innerHTML" not in WALLET_PAGE
