from pathlib import Path

def test_parent_can_drive_listening_and_emotion_state():
    page = Path("static/face/index.html").read_text()
    assert "tazvera-listening" in page
    assert "listening.setListening(state.listening)" in page
    assert "tazvera-emotion" in page
    assert "expressions.setEmotion(state.emotion)" in page
