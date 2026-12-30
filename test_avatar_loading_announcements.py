from pathlib import Path

def test_avatar_loading_feedback_has_live_status_and_error_alert():
    page = Path("static/face/index.html").read_text()
    status = Path("static/face/avatar-status.js").read_text()
    assert 'role="status"' in page and 'aria-live="polite"' in page
    # the alert role is set by the status controller on error
    assert '"role",state==="error"?"alert":"status"' in status
