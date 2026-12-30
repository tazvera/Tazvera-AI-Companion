from pathlib import Path

def test_gaze_controller_is_smooth_bounded_and_disposable():
    source = Path("static/face/gaze.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "Math.max(-1,Math.min(1" in source
    assert "Math.exp(-Math.min(.05" in source
    assert "removeEventListener('pointermove'" in source
    assert "createGaze" in page
