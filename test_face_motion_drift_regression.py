from pathlib import Path

def test_all_secondary_bone_controllers_assign_bounded_offsets():
    gaze = Path("static/face/gaze.js").read_text()
    gestures = Path("static/face/gestures.js").read_text()
    posture = Path("static/face/posture.js").read_text()
    listening = Path("static/face/listening.js").read_text()
    assert "poseLayer.addChannel('gaze',head,'x',pitch,1,20)" in gaze
    assert "if(left)add(left,'z',wave)" in gestures
    assert "poseLayer.addChannel('posture',spine,'x',offset,1,5)" in posture
    assert "active=!!value" in listening
    assert "poseLayer.addChannel('gesture',bone,axis,value,1,8)" in gestures
