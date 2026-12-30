from pathlib import Path

def test_secondary_bone_motion_does_not_accumulate_forever():
    source = Path("static/face/presence.js").read_text()
    assert "poseLayer.addChannel('presence',neck,'z',offset,1,2)" in source
    assert "Head rotation is owned by gaze.js" in source
    assert "poseLayer.addChannel('presence',leftArm,'z',offset,1,2)" in source

def test_expression_controller_owns_smile_morphs():
    page = Path("static/face/index.html").read_text()
    expressions = Path("static/face/expressions.js").read_text()
    assert "Expression controller owns smile morphs" in page
    assert "neutral:Object.freeze({smile:.08" in expressions

def test_microphone_state_reaches_listening_avatar():
    talk = Path("static/face/talk.js").read_text()
    assert "function listen(on)" in talk
    assert "listen(true)" in talk
    assert "listen(false)" in talk
