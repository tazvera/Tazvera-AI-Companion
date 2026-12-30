from pathlib import Path

def test_gaze_uses_bounded_absolute_rotation_not_accumulating_deltas():
    source = Path("static/face/gaze.js").read_text()
    assert "poseLayer.addChannel('gaze',head,'y',yaw,1,20)" in source
    assert "poseLayer.addChannel('gaze',head,'x',pitch,1,20)" in source
    assert "lastPointer=performance.now()" in source
    assert "head.rotation.y+=currentX" not in source
