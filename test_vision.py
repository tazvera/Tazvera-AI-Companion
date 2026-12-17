import base64

import pytest
from fastapi.testclient import TestClient

from config import Settings
from local_vision import (
    CameraConsentError,
    LocalVisionAnalyzer,
    PostureCue,
    VisionRuntimeUnavailableError,
)
from main import create_app


def detector(face_count: int = 1, attention: float = 0.8, posture=PostureCue.ATTENTIVE_FORWARD):
    return lambda frame: (face_count, attention, posture)


def analyzer(**overrides) -> LocalVisionAnalyzer:
    options = {"detector_callable": detector()}
    options.update(overrides)
    return LocalVisionAnalyzer(**options)


def app_with(**overrides):
    settings = Settings(vision_enabled=True, **overrides)
    return create_app(settings, vision=analyzer())


# --- consent and payload limits -------------------------------------------


def test_analysis_requires_consent():
    with pytest.raises(CameraConsentError):
        analyzer().analyze_frame(b"frame", camera_consent=False)


def test_consent_must_be_true_not_truthy():
    with pytest.raises(CameraConsentError):
        analyzer().analyze_frame(b"frame", camera_consent=1)  # type: ignore[arg-type]


def test_an_empty_frame_is_refused():
    with pytest.raises(ValueError, match="empty"):
        analyzer().analyze_frame(b"", camera_consent=True)


def test_an_oversized_frame_is_refused():
    with pytest.raises(ValueError, match="byte limit"):
        analyzer(max_frame_bytes=10).analyze_frame(b"x" * 20, camera_consent=True)


def test_a_missing_vision_runtime_is_an_outage(monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "cv2", None)

    with pytest.raises(VisionRuntimeUnavailableError, match="OpenCV"):
        LocalVisionAnalyzer(detector_callable=None).analyze_frame(
            b"frame", camera_consent=True
        )


# --- single frame ----------------------------------------------------------


def test_a_face_is_reported_without_storing_anything():
    result = analyzer().analyze_frame(b"frame", camera_consent=True)

    assert result.signal.face_detected is True
    assert result.signal.face_count == 1
    assert result.signal.posture_cue is PostureCue.ATTENTIVE_FORWARD
    assert result.frame_retained is False
    assert result.biometric_identity_stored is False


def test_attention_is_clamped_to_the_range():
    result = analyzer(detector_callable=detector(attention=4.2)).analyze_frame(
        b"frame", camera_consent=True
    )

    assert result.signal.attention_score == 0.98


def test_no_face_means_no_presence():
    result = analyzer(detector_callable=detector(face_count=0, attention=0.0)).analyze_frame(
        b"frame", camera_consent=True
    )

    assert result.signal.face_detected is False
    assert result.signal.face_count == 0


# --- sequence summary (added beyond the pack) -----------------------------


def test_a_sequence_summarises_presence_and_attention():
    answers = [
        (1, 0.9, PostureCue.ATTENTIVE_FORWARD),
        (1, 0.7, PostureCue.ATTENTIVE_FORWARD),
        (0, 0.0, PostureCue.UNKNOWN),
    ]
    calls = {"n": 0}

    def sequential(frame):
        result = answers[calls["n"]]
        calls["n"] += 1
        return result

    result = analyzer(detector_callable=sequential).analyze_sequence(
        [b"a", b"b", b"c"], camera_consent=True
    )

    assert result.frames_analysed == 3
    assert result.frames_with_face == 2
    assert result.presence_rate == pytest.approx(0.6667, abs=0.001)
    assert result.average_attention == pytest.approx(0.5333, abs=0.001)
    assert result.dominant_posture is PostureCue.ATTENTIVE_FORWARD
    assert result.frame_retained is False
    assert result.biometric_identity_stored is False


def test_a_sequence_needs_at_least_one_frame():
    with pytest.raises(ValueError, match="At least one frame"):
        analyzer().analyze_sequence([], camera_consent=True)


def test_a_sequence_requires_consent():
    with pytest.raises(CameraConsentError):
        analyzer().analyze_sequence([b"a"], camera_consent=False)


# --- endpoints -------------------------------------------------------------


def test_analyze_endpoint_returns_a_signal():
    client = TestClient(app_with())

    response = client.post(
        "/vision/analyze",
        json={
            "frame_base64": base64.b64encode(b"frame").decode("ascii"),
            "camera_consent": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["signal"]["face_detected"] is True
    assert body["frame_retained"] is False
    assert body["biometric_identity_stored"] is False


def test_analyze_endpoint_needs_consent():
    client = TestClient(app_with())

    response = client.post(
        "/vision/analyze",
        json={
            "frame_base64": base64.b64encode(b"frame").decode("ascii"),
            "camera_consent": False,
        },
    )

    assert response.status_code == 403


def test_analyze_endpoint_rejects_bad_base64():
    client = TestClient(app_with())

    response = client.post(
        "/vision/analyze",
        json={"frame_base64": "!!!", "camera_consent": True},
    )

    assert response.status_code == 422


def test_vision_endpoints_are_503_when_vision_is_disabled():
    client = TestClient(create_app(Settings(vision_enabled=False)))

    response = client.post(
        "/vision/analyze",
        json={"frame_base64": base64.b64encode(b"frame").decode("ascii")},
    )

    assert response.status_code == 503


def test_sequence_endpoint_summarises_frames():
    answers = [(1, 0.9, PostureCue.ATTENTIVE_FORWARD), (0, 0.0, PostureCue.UNKNOWN)]
    calls = {"n": 0}

    def sequential(frame):
        result = answers[calls["n"]]
        calls["n"] += 1
        return result

    # Sequence is served by the movement engine (Vision Test 2.1). Inject a
    # landmark detector that mirrors the presence sequence so the endpoint
    # still reports frames_analysed and presence_rate correctly.
    from vision_cues import FacialLandmarksObservation, LocalVisionEngine

    def landmark_sequential(frame):
        count, attention, posture = sequential(frame)
        return FacialLandmarksObservation(
            face_detected=count > 0,
            face_count=count,
            detection_confidence=attention,
        )

    movement = LocalVisionEngine(landmark_detector=landmark_sequential)
    app = create_app(
        Settings(vision_enabled=True),
        vision=analyzer(detector_callable=sequential),
        movement=movement,
    )
    client = TestClient(app)

    response = client.post(
        "/vision/sequence",
        json={
            "frames_base64": [
                base64.b64encode(b"a").decode("ascii"),
                base64.b64encode(b"b").decode("ascii"),
            ],
            "camera_consent": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["frames_analysed"] == 2
    assert body["presence_rate"] == 0.5
    assert "eye_movement_summary" in body


def test_vision_endpoints_respect_the_client_key():
    client = TestClient(
        create_app(Settings(vision_enabled=True, client_api_key="s3cret"), vision=analyzer())
    )

    assert client.post(
        "/vision/analyze",
        json={"frame_base64": base64.b64encode(b"f").decode("ascii")},
    ).status_code == 401


# --- honest presence-only signals (Phase 4) ---------------------------------


def test_opencv_path_does_not_claim_attention_or_posture(monkeypatch):
    """Haar cascade only detects presence. Attention/posture must stay unknown."""
    class FakeCascade:
        def detectMultiScale(self, *args, **kwargs):
            return [(10, 10, 40, 40)]  # one face box

    class FakeCV2:
        data = type("d", (), {"haarcascades": ""})()
        CascadeClassifier = lambda *a, **k: FakeCascade()
        IMREAD_GRAYSCALE = 0

        @staticmethod
        def imdecode(buf, flags):
            return object()  # non-None so decode "succeeds"

    import sys
    monkeypatch.setitem(sys.modules, "cv2", FakeCV2())
    monkeypatch.setitem(sys.modules, "numpy", type(sys)("numpy"))
    sys.modules["numpy"].frombuffer = lambda b, dtype=None: b
    sys.modules["numpy"].uint8 = "uint8"

    result = LocalVisionAnalyzer(detector_callable=None).analyze_frame(
        b"\x89PNG", camera_consent=True
    )
    assert result.signal.face_detected is True
    assert result.signal.face_count == 1
    assert result.signal.attention_score == 0.0
    assert result.signal.posture_cue is PostureCue.UNKNOWN
    assert result.frame_retained is False
    assert result.biometric_identity_stored is False
    assert result.backend == "opencv_local"


def test_vision_route_accepts_payload_up_to_vision_max():
    """Middleware must allow Content-Length up to vision_max_bytes for /vision/*."""
    settings = Settings(vision_enabled=True, vision_max_bytes=200_000, max_request_bytes=65_536)
    client = TestClient(create_app(settings, vision=analyzer()))
    # 100 KB declared length is over the chat default but under vision limit
    payload = {
        "frame_base64": base64.b64encode(b"x" * 1000).decode("ascii"),
        "camera_consent": True,
    }
    response = client.post(
        "/vision/analyze",
        json=payload,
        headers={"Content-Length": "100000"},
    )
    # Content-Length is set by the client library; we only check it is not 413
    # when the body is small. The important check is the middleware path limit.
    assert response.status_code != 413


def test_vision_route_rejects_oversized_content_length():
    settings = Settings(vision_enabled=True, vision_max_bytes=10_000, max_request_bytes=65_536)
    client = TestClient(create_app(settings, vision=analyzer()))
    response = client.post(
        "/vision/analyze",
        content=b'{"frame_base64":"YQ==","camera_consent":true}',
        headers={
            "Content-Type": "application/json",
            "Content-Length": "50000",
        },
    )
    assert response.status_code == 413
