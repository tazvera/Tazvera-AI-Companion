from pathlib import Path

def test_posture_offsets_compose_with_animation_clip_pose():
    source = Path("static/face/posture.js").read_text()
    assert "spine.rotation.x=spineBase+amount*.08" in source
    assert "hips.rotation.z=hipsBase+Math.sin(elapsed/1.8)" in source
    assert "spineBase" in source and "hipsBase" in source
