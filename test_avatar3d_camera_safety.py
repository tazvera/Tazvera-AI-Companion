from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGE = ROOT / "static" / "avatar3d" / "index.html"
ENGINE = ROOT / "static" / "avatar3d" / "avatar_3d_engine.js"


def test_live_face_does_not_open_a_second_camera():
    page = PAGE.read_text(encoding="utf-8")
    assert "getUserMedia" not in page
    assert "startLiveFace" not in page
    assert "stopLiveFace" not in page


def test_live_face_uses_the_single_engine_camera_owner():
    page = PAGE.read_text(encoding="utf-8")
    assert "window.tazvera3dEngine = engine" in page
    assert 'liveFace.addEventListener("change"' in page
    assert "engine.startCamera(true)" in page
    assert "engine.stopCamera()" in page


def test_page_does_not_bypass_engine_for_protected_vision_routes():
    page = PAGE.read_text(encoding="utf-8")
    assert 'fetch("/vision/movement"' not in page
    assert 'fetch("/avatar/state"' not in page


def test_camera_requires_explicit_consent():
    engine = ENGINE.read_text(encoding="utf-8")
    assert "if (hasConsent !== true)" in engine
    assert "cameraConsent !== true" in engine


def test_duplicate_camera_start_is_blocked():
    engine = ENGINE.read_text(encoding="utf-8")
    assert "this._cameraStarting || this._cameraStream" in engine


def test_stop_invalidates_pending_camera_session():
    engine = ENGINE.read_text(encoding="utf-8")
    assert "this._cameraSession += 1" in engine
    assert "sessionId !== this._cameraSession" in engine


def test_stop_does_not_clear_in_flight_request_guard():
    engine = ENGINE.read_text(encoding="utf-8")
    stop_body = engine.split("    stopCamera() {", 1)[1].split("    async _captureTick", 1)[0]
    assert "this._requestInFlight = false" not in stop_body
    assert "Do not clear _requestInFlight" in stop_body


def test_stream_is_released_on_error_and_stop():
    engine = ENGINE.read_text(encoding="utf-8")
    assert "this._stopStream(stream)" in engine
    assert "this._stopStream(this._cameraStream)" in engine


def test_engine_sends_client_api_key_when_present():
    engine = ENGINE.read_text(encoding="utf-8")
    assert "headers: this.getHeaders()" in engine
    assert 'h["X-Tazvera-Key"] = this._clientApiKey' in engine


def test_glb_model_uses_engine_face_state():
    page = PAGE.read_text(encoding="utf-8")
    assert "window.tazvera3dEngine.state" in page
