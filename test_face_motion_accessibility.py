from pathlib import Path

def test_avatar_honors_reduced_motion_and_cleans_up():
    source = Path("static/face/motion-policy.js").read_text()
    page = Path("static/face/index.html").read_text()
    assert "prefers-reduced-motion: reduce" in source
    assert "getDelta(timer.getDelta())" in page
    assert "motion.dispose()" in page
    assert "gaze.dispose()" in page
    assert "R.dispose()" in page
