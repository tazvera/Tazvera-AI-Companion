from pathlib import Path

def test_expression_presets_are_allowlisted_and_smoothed():
    source = Path("static/face/expressions.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "const PRESETS=" in source
    # the presets now blend through the shared time-based emotion envelope
    assert "envelope.setEmotion(normalizeEmotionName(name))" in source
    assert "createEmotionEnvelope({durationMs:420,easing:'smooth'})" in source
    assert "createExpressions" in page
