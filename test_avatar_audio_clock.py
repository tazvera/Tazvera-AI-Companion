from pathlib import Path

def test_audio_clock_and_viseme_payloads_are_validated():
    page = Path("static/face/index.html").read_text()
    assert "Number.isFinite(ms)" in page
    assert "Math.max(0,ms)" in page
    assert "Array.isArray(d.frames)?d.frames:[]" in page
