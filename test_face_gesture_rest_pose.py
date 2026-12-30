from pathlib import Path

def test_gesture_controller_captures_rest_pose_and_matches_common_rig_names():
    source = Path("static/face/gestures.js").read_text()
    assert "if(left)leftBase=left.rotation.z" in source
    assert "if(right)rightBase=right.rotation.z" in source
    assert "lefthand$" in source and "righthand$" in source
    assert "left.rotation.z=leftBase+wave" in source
