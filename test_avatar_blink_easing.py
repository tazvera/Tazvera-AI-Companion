from pathlib import Path

def test_eye_blinks_use_eased_close_and_open_phases():
    page = Path("static/face/index.html").read_text()
    assert "blinkEnd=t+.14" in page
    assert "const b=t<blinkEnd?1:0" in page
    assert "set('AK_09_EyeBlinkLeft',b)" in page
