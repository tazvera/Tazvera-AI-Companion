from pathlib import Path

def test_posture_modes_are_allowlisted_and_eased():
    source = Path("static/face/posture.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "['speaking','listening'].includes(value)" in source
    assert "Math.exp(-d*2.2)" in source
    assert "createPosture" in page
