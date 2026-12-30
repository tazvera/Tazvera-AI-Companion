from pathlib import Path

def test_speech_gestures_layer_over_current_mixer_pose():
    source = Path("static/face/gestures.js").read_text()
    assert "if(left)add(left,'z',wave)" in source
    assert "if(right)add(right,'z',-Math.sin(phase*2.1+1.1)*weight*.035)" in source
    assert "poseLayer.addChannel('gesture',bone,axis,value,1,8)" in source
