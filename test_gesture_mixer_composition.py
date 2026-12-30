from pathlib import Path

def test_speech_gestures_layer_over_current_mixer_pose():
    source = Path("static/face/gestures.js").read_text()
    assert "left.rotation.z=leftBase+wave" in source
    assert "right.rotation.z=rightBase-" in source
    assert "leftBase" in source and "rightBase" in source
