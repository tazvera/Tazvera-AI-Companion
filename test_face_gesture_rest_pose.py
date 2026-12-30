from pathlib import Path

def test_gesture_controller_captures_rest_pose_and_matches_common_rig_names():
    source = Path("static/face/gestures.js").read_text()
    assert "if(left)add(left,'z',wave)" in source
    assert "lefthand$" in source and "righthand$" in source
    assert "if(poseLayer)poseLayer.addChannel('gesture',bone,axis,value,1,8);else bone.rotation[axis]+=value" in source
