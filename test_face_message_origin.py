from pathlib import Path

def test_face_iframe_accepts_messages_only_from_same_origin_parent():
    page = Path("static/face/index.html").read_text()
    assert "ev.source!==parent" in page
    assert "ev.origin!==location.origin" in page
