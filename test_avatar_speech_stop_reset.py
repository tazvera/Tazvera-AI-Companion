from pathlib import Path

def test_speech_stop_resets_mouth_presence_gestures_and_posture():
    page = Path("static/face/index.html").read_text()
    handler = page.split("tazvera-visemes-stop", 1)[1].split("\n", 1)[0]
    assert "frames=null" in handler and "clock=0" in handler
    assert "mouthGoal=0" in handler and "talking=false" in handler
    assert "presence.setState({speaking:false,energy:0})" in handler
    assert "gestures.setSpeaking(false)" in handler
    assert "posture.setMode('neutral')" in handler
