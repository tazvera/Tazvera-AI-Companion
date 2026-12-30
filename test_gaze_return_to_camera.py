from pathlib import Path

def test_idle_gaze_returns_to_camera_after_pointer_inactivity():
    source = Path("static/face/gaze.js").read_text()
    assert "performance.now()-lastPointer>2200" in source
    assert "targetX=0;targetY=0" in source
    assert "currentX+=(targetX-currentX)*k" in source
