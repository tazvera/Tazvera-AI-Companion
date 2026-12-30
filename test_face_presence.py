from pathlib import Path


def test_human_presence_runtime_is_integrated_after_mixer_update():
    page = Path("static/face/index.html").read_text()
    runtime = Path("static/face/presence.js").read_text()
    assert "createHumanPresence" in page
    assert "mixer.update(dt);if(poseLayer)poseLayer.beginFrame();if(presence)" in page
    assert "function update(deltaSeconds)" in runtime


def test_presence_motion_is_bounded_and_uses_explicit_state():
    runtime = Path("static/face/presence.js").read_text()
    assert "clamp(Number(deltaSeconds) || 0, 0, 0.05)" in runtime
    assert "setState(next)" in runtime
    assert "navigator.mediaDevices" not in runtime
