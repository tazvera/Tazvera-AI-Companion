from pathlib import Path

def test_gaze_offsets_layer_over_current_head_animation():
    source = Path("static/face/gaze.js").read_text()
    assert "head.rotation.y+=" in source
    assert "head.rotation.x+=" in source
    assert "baseCaptured" not in source
