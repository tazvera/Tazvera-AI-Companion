from pathlib import Path

def test_avatar_state_morph_inputs_are_finite_and_bounded():
    page = Path("static/face/index.html").read_text()
    state = Path("static/face/conversation-state.js").read_text()
    # the page reads the clamped snapshot; the clamping lives in conversation-state.js
    assert "mouthGoal=state.mouthOpen" in page
    assert "morphs.set('external','AK_03_BrowInnerUp',state.browRaise)" in page
    assert "finiteRange(message.state.mouth_open,0,1,0)" in state
    assert "finiteRange(message.state.brow_raise,0,1,0)" in state
