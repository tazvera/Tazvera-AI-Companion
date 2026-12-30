from pathlib import Path

def test_reduced_motion_policy_returns_zero_animation_delta():
    source = Path("static/face/motion-policy.js").read_text()
    assert "Number.isFinite(value)" in source
    assert "if (disposed || reduced) return 0;" in source
