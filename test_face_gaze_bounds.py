from pathlib import Path

def test_gaze_uses_bounded_absolute_rotation_not_accumulating_deltas():
    source = Path("static/face/gaze.js").read_text()
    assert "head.rotation.y=baseY+currentX*.065+idle" in source
    assert "head.rotation.x=baseX-currentY*.04" in source
    assert "lastPointer=performance.now()" in source
    assert "head.rotation.y+=currentX" not in source
