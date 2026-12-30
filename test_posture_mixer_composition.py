from pathlib import Path

def test_posture_offsets_compose_with_animation_clip_pose():
    source = Path("static/face/posture.js").read_text()
    assert "spine.rotation.x+=amount*.08" in source
    assert "hips.rotation.z+=Math.sin(elapsed/1.8)" in source
    assert "spineBase" not in source and "hipsBase" not in source
