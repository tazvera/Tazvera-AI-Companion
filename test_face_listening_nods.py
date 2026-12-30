from pathlib import Path

def test_listening_cues_are_small_and_state_driven():
    source = Path("static/face/listening.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "function setListening(value)" in source
    assert "Math.sin(phase*2.4)*.014" in source
    assert "createListening" in page
