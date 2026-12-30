from pathlib import Path

def test_speech_gestures_layer_over_current_mixer_pose():
    source = Path("static/face/gestures.js").read_text()
    assert "left.rotation.z+=wave" in source
    assert "right.rotation.z-=" in source
    assert "leftBase" not in source and "rightBase" not in source
