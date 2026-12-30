from pathlib import Path

def test_posture_offsets_compose_with_animation_clip_pose():
    source = Path("static/face/posture.js").read_text()
    assert "poseLayer.addChannel('posture',spine,'x',offset,1,5)" in source
    assert "poseLayer.addChannel('posture',hips,'z',offset,1,5)" in source
    assert "else spine.rotation.x+=offset" in source
