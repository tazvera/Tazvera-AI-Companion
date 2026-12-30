from pathlib import Path

def test_presence_motion_composes_additively_after_animation_mixer():
    source = Path("static/face/presence.js").read_text()
    assert "neck.rotation.z +=" in source
    assert "spine.rotation.z +=" in source
    assert "leftArm.rotation.z +=" in source
    assert "rightArm.rotation.z -=" in source
    assert "base.get(" not in source
