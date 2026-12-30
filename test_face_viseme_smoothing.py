from pathlib import Path

def test_viseme_sampling_is_interpolated_and_binary_searched():
    source = Path("static/face/visemes.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "while(lo+1<hi)" in source
    assert "ratio=(t-Number(a.time_ms))/span" in source
    assert "sampleViseme(frames,clock)" in page
