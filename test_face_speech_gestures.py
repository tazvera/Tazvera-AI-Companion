from pathlib import Path

def test_speech_gestures_are_gated_by_speaking_state():
    source = Path("static/face/gestures.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "function setSpeaking(value)" in source
    assert "weight*.035" in source
    assert "createGestures" in page
    assert "gestures.setSpeaking(talking)" in page
