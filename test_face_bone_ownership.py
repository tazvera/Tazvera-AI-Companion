from pathlib import Path

def test_avatar_bone_ownership_avoids_controller_conflicts():
    gaze = Path("static/face/gaze.js").read_text()
    listening = Path("static/face/listening.js").read_text()
    gestures = Path("static/face/gestures.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "setListening(value)" in gaze
    assert "listening?Math.sin(phase*2.4)*.014:0" in gaze
    assert "function update(){if(disposed)return}" in listening
    assert "if(left)add(left,'z',wave)" in gestures
    assert "gaze.setListening(state.listening)" in page
