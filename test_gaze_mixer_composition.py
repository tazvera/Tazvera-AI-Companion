from pathlib import Path

def test_gaze_offsets_layer_over_current_head_animation():
    source = Path("static/face/gaze.js").read_text()
    assert "poseLayer.addChannel('gaze',head,'y',yaw,1,20)" in source
    assert "poseLayer.addChannel('gaze',head,'x',pitch,1,20)" in source
    assert "else{head.rotation.y=baseHeadRotation.y+yaw;head.rotation.x=baseHeadRotation.x+pitch}" in source
