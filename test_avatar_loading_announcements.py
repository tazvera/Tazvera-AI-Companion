from pathlib import Path

def test_avatar_loading_feedback_has_live_status_and_error_alert():
    page = Path("static/face/index.html").read_text()
    assert 'role="status"' in page and 'aria-live="polite"' in page
    assert "setAttribute('role','alert')" in page
