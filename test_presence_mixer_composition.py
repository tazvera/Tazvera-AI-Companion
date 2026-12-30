from pathlib import Path

def test_presence_motion_composes_additively_after_animation_mixer():
    source = Path("static/face/presence.js").read_text()
    assert "neck.rotation.z = base.get(neck).z +" in source
    assert "spine.rotation.z = base.get(spine).z +" in source
    assert "leftArm.rotation.z = base.get(leftArm).z +" in source
    assert "rightArm.rotation.z = base.get(rightArm).z -" in source
    assert "base.get(" in source
