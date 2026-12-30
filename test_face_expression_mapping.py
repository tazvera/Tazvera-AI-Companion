from pathlib import Path

def test_expression_presets_are_allowlisted_and_smoothed():
    source = Path("static/face/expressions.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "const PRESETS=" in source
    assert "PRESETS[normalizeEmotionName(name)]" in source
    assert "Math.exp(-safeDt*4)" in source
    assert "createExpressions" in page
