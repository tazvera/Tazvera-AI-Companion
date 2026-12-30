from pathlib import Path

def test_presence_resolves_common_humanoid_bone_aliases():
    source = Path("static/face/presence.js").read_text()
    assert "find(/head$/i)" in source
    assert "leftarm$|arm_l$" in source
    assert "rightarm$|arm_r$" in source
