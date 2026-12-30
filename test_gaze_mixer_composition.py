from pathlib import Path

def test_gaze_offsets_layer_over_current_head_animation():
    source = Path("static/face/gaze.js").read_text()
    assert "head.rotation.y=baseY+" in source
    assert "head.rotation.x=baseX" in source
    assert "baseCaptured" in source
