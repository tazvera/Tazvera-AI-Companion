from pathlib import Path

def test_viseme_message_requires_array_payload():
    page = Path("static/face/index.html").read_text()
    assert "frames=normalizeVisemeFrames(state.visemes||[])" in page
