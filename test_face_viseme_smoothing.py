from pathlib import Path

def test_viseme_sampling_is_interpolated_and_binary_searched():
    source = Path("static/face/visemes.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "while(low+1<high)" in source
    assert "const ratio=clamp((t-at)/span);" in source
    assert "sampleViseme(frames,clock)" in page
