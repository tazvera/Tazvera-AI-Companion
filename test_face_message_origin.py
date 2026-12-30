from pathlib import Path

def test_face_iframe_accepts_messages_only_from_same_origin_parent():
    page = Path("static/face/index.html").read_text()
    module = Path("static/face/viseme-validation.js").read_text()
    assert "isTrustedAvatarMessage(ev,parent,location.origin)" in page
    assert "event.source === parentWindow" in module
    assert "event.origin === origin" in module
