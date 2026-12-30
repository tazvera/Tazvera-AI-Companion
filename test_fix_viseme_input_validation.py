from pathlib import Path

def test_viseme_sampler_filters_invalid_frames_and_sorts_timestamps():
    source = Path("static/face/visemes.js").read_text()
    assert "frames.filter(f=>f&&Number.isFinite(Number(f.time_ms))" in source
    assert ".sort((a,b)=>a.time_ms-b.time_ms)" in source
    assert "if(!valid.length)return 0" in source
