from pathlib import Path

def test_all_secondary_bone_controllers_assign_bounded_offsets():
    gaze = Path("static/face/gaze.js").read_text()
    gestures = Path("static/face/gestures.js").read_text()
    posture = Path("static/face/posture.js").read_text()
    listening = Path("static/face/listening.js").read_text()
    assert "baseCaptured=false" in gaze and "baseCaptured=true" in gaze
    assert "left.rotation.z=leftBase+wave" in gestures
    assert "spine.rotation.x=spineBase+amount*.08" in posture
    assert "active=!!value" in listening
    assert "head.rotation.x=baseX" in gaze
