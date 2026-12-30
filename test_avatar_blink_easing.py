from pathlib import Path

def test_eye_blinks_use_eased_close_and_open_phases():
    page = Path("static/face/index.html").read_text()
    assert "blinkStart=t;blinkEnd=t+.16" in page
    assert "const blinkEase=x=>x*x*(3-2*x)" in page
    assert "1-blinkEase((blinkPhase-.5)*2)" in page
