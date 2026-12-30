from pathlib import Path

def test_audio_clock_and_viseme_payloads_are_validated():
    page = Path("static/face/index.html").read_text()
    module = Path("static/face/viseme-validation.js").read_text()
    # the clock and the frames are validated in viseme-validation.js now
    assert "clock=state.audioTimeMs" in page
    assert "frames=normalizeVisemeFrames(state.visemes||[])" in page
    assert "if (!Number.isFinite(time)) return null;" in module
    assert "if (!Array.isArray(input)) return [];" in module
