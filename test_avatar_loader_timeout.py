from pathlib import Path

def test_avatar_asset_loading_has_timeout_fallback():
    page = Path("static/face/index.html").read_text()
    assert "Avatar assets timed out" in page
    assert "Promise.race([Promise.all" in page
