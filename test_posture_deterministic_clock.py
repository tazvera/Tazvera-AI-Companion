from pathlib import Path

def test_posture_clock_uses_frame_delta_not_wall_clock():
    source = Path("static/face/posture.js").read_text()
    assert "elapsed+=d" in source
    assert "Math.sin(elapsed/1.8)" in source
    assert "performance.now()" not in source
