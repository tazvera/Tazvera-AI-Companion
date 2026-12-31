from pathlib import Path

def test_presence_motion_composes_additively_after_animation_mixer():
    source = Path("static/face/presence.js").read_text()
    assert "poseLayer.addChannel('presence',neck,'z',offset,1,2)" in source
    assert "poseLayer.addChannel('presence',spine,'z',offset,1,2)" in source
    assert "poseLayer.addChannel('presence',leftArm,'z',offset,1,2)" in source
    assert "poseLayer.addChannel('presence',rightArm,'z',offset,1,2)" in source
    assert "else { neck.rotation.z += offset; neck.rotation.x += nod*.35; }" in source
