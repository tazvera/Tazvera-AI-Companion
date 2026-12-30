from pathlib import Path

def test_gesture_module_has_valid_function_boundaries_and_single_rest_capture():
    source = Path("static/face/gestures.js").read_text()
    assert r"\n function setSpeaking" not in source
    assert source.count("if(left)leftBase=left.rotation.z") == 1
    assert source.count("if(right)rightBase=right.rotation.z") == 1
