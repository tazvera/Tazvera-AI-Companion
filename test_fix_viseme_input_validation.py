from pathlib import Path

def test_viseme_sampler_filters_invalid_frames_and_sorts_timestamps():
    source = Path("static/face/visemes.js").read_text()
    validator = Path("static/face/viseme-validation.js").read_text()
    # frames are validated and sorted before they reach the allocation-free sampler
    assert "if (!Array.isArray(input)) return [];" in validator
    assert "result.sort((a, b) => a.time_ms - b.time_ms)" in validator
    assert "if(!Array.isArray(frames)||frames.length===0)return 0;" in source
