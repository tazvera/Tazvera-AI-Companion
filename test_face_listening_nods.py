from pathlib import Path

def test_listening_cues_are_small_and_state_driven():
    source = Path("static/face/listening.js").read_text()
    gaze = Path("static/face/gaze.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "function setListening(value)" in source
    # the head nod itself is owned by the gaze controller now
    assert "Math.sin(phase*2.4)*.014" in gaze
    assert "createListening" in page
