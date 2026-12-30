from pathlib import Path

def test_avatar_state_morph_inputs_are_finite_and_bounded():
    page = Path("static/face/index.html").read_text()
    assert "const mouth=Number(d.state.mouth_open),brow=Number(d.state.brow_raise)" in page
    assert "Number.isFinite(mouth)?Math.max(0,Math.min(1,mouth)):0" in page
    assert "Number.isFinite(brow)?Math.max(0,Math.min(1,brow)):0" in page
