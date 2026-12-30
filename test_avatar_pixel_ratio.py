from pathlib import Path

def test_avatar_pixel_ratio_is_capped_on_mobile():
    page = Path("static/face/index.html").read_text()
    assert "Math.min(window.devicePixelRatio||1,1.5)" in page
