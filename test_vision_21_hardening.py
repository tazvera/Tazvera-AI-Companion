"""Vision Test 2.1 hardening: real iris landmarks, sequence movement, API limits."""

from __future__ import annotations

import base64
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from vision_cues import (
    extract_iris_offsets_from_landmarks,
    LocalVisionEngine,
    FacialLandmarksObservation,
    EyeMovementState,
)


# --- 1. Real iris geometry from MediaPipe-style landmarks -----------------


class _LM:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y


def _make_landmarks_looking(direction: str):
    """Build 478 fake MediaPipe landmarks with controllable iris position."""
    lms = [_LM(0.5, 0.5) for _ in range(478)]
    # Left eye: outer=33, inner=133, upper=159, lower=145, iris=468
    lms[33] = _LM(0.30, 0.40)
    lms[133] = _LM(0.45, 0.40)
    lms[159] = _LM(0.375, 0.35)
    lms[145] = _LM(0.375, 0.45)
    # Right eye: inner=362, outer=263, upper=386, lower=374, iris=473
    lms[362] = _LM(0.55, 0.40)
    lms[263] = _LM(0.70, 0.40)
    lms[386] = _LM(0.625, 0.35)
    lms[374] = _LM(0.625, 0.45)

    # Default iris centers (middle of eye)
    left_cx, left_cy = 0.375, 0.40
    right_cx, right_cy = 0.625, 0.40

    if direction == "left":
        left_cx, right_cx = 0.32, 0.57
    elif direction == "right":
        left_cx, right_cx = 0.43, 0.68
    elif direction == "up":
        left_cy, right_cy = 0.36, 0.36
    elif direction == "down":
        left_cy, right_cy = 0.44, 0.44

    lms[468] = _LM(left_cx, left_cy)
    lms[473] = _LM(right_cx, right_cy)
    return lms


def test_extract_iris_offsets_center():
    hx, vy = extract_iris_offsets_from_landmarks(_make_landmarks_looking("center"))
    assert hx is not None and vy is not None
    assert abs(hx) < 0.15
    assert abs(vy) < 0.15


def test_extract_iris_offsets_gaze_left():
    hx, vy = extract_iris_offsets_from_landmarks(_make_landmarks_looking("left"))
    assert hx is not None
    assert hx < -0.15  # negative = left


def test_extract_iris_offsets_gaze_right():
    hx, vy = extract_iris_offsets_from_landmarks(_make_landmarks_looking("right"))
    assert hx is not None
    assert hx > 0.15


def test_extract_iris_offsets_gaze_up():
    hx, vy = extract_iris_offsets_from_landmarks(_make_landmarks_looking("up"))
    assert vy is not None
    assert vy < -0.15  # negative = up


def test_extract_iris_offsets_gaze_down():
    hx, vy = extract_iris_offsets_from_landmarks(_make_landmarks_looking("down"))
    assert vy is not None
    assert vy > 0.15


def test_eye_gaze_uses_iris_offsets():
    obs = FacialLandmarksObservation(
        face_detected=True,
        detection_confidence=0.95,
        eye_aspect_ratio=0.28,
        iris_horizontal_offset=-0.45,
        iris_vertical_offset=0.05,
    )
    engine = LocalVisionEngine(
        landmark_detector=lambda b: obs,
    )
    analysis, _ = engine.analyze_frame(b"FRAME", camera_consent=True)
    assert analysis.eye_movement.state == EyeMovementState.GAZE_LEFT.value
    assert analysis.eye_movement.evidence_available is True
    assert analysis.iris_horizontal_offset == pytest.approx(-0.45)


# --- 2. /vision/sequence must return movement summaries -------------------


def _tiny_jpeg_b64() -> str:
    # Minimal valid-looking bytes; engine uses injected detector
    return base64.b64encode(b"\xff\xd8\xff\xd9fake").decode()


def test_vision_sequence_includes_movement_summaries():
    def detector(frame: bytes) -> FacialLandmarksObservation:
        return FacialLandmarksObservation(
            face_detected=True,
            detection_confidence=0.9,
            eye_aspect_ratio=0.28,
            iris_horizontal_offset=0.0,
            iris_vertical_offset=0.0,
            mouth_aspect_ratio=0.05,
            eyebrow_height_ratio=0.30,
            head_yaw=0.0,
            head_pitch=0.0,
        )

    engine = LocalVisionEngine(landmark_detector=detector)
    app = create_app(
        Settings(vision_enabled=True),
        movement=engine,
    )
    client = TestClient(app)
    payload = {
        "frames_base64": [_tiny_jpeg_b64(), _tiny_jpeg_b64()],
        "camera_consent": True,
    }
    r = client.post("/vision/sequence", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "eye_movement_summary" in body
    assert "lip_movement_summary" in body
    assert "eyebrow_movement_summary" in body
    assert "head_movement_summary" in body
    assert body["frames_retained"] is False
    assert body["biometric_identity_stored"] is False
    assert body["attention_claimed"] is False
    assert body["emotion_claimed"] is False


def test_vision_sequence_requires_consent():
    engine = LocalVisionEngine(
        landmark_detector=lambda b: FacialLandmarksObservation(face_detected=False)
    )
    app = create_app(Settings(vision_enabled=True), movement=engine)
    client = TestClient(app)
    r = client.post(
        "/vision/sequence",
        json={"frames_base64": [_tiny_jpeg_b64()], "camera_consent": False},
    )
    assert r.status_code == 403


# --- 3. /vision/movement body size + rate limit already on path; assert ---


def test_vision_movement_rejects_oversized_content_length():
    settings = Settings(
        vision_enabled=True,
        vision_max_bytes=5_000,
        max_request_bytes=65_536,
    )
    engine = LocalVisionEngine(
        landmark_detector=lambda b: FacialLandmarksObservation(face_detected=False)
    )
    client = TestClient(create_app(settings, movement=engine))
    r = client.post(
        "/vision/movement",
        json={"frame_base64": _tiny_jpeg_b64(), "camera_consent": True},
        headers={"Content-Length": "9000"},
    )
    assert r.status_code == 413


def test_vision_movement_is_rate_limited():
    settings = Settings(
        vision_enabled=True,
        rate_limit_requests=2,
        rate_limit_window_seconds=60,
    )
    engine = LocalVisionEngine(
        landmark_detector=lambda b: FacialLandmarksObservation(face_detected=False)
    )
    client = TestClient(create_app(settings, movement=engine))
    body = {"frame_base64": _tiny_jpeg_b64(), "camera_consent": True}
    assert client.post("/vision/movement", json=body).status_code == 200
    assert client.post("/vision/movement", json=body).status_code == 200
    limited = client.post("/vision/movement", json=body)
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers


# --- 4. Privacy: no identity fields, no retained frames -------------------


def test_movement_response_privacy_flags():
    obs = FacialLandmarksObservation(
        face_detected=True,
        detection_confidence=0.9,
        eye_aspect_ratio=0.25,
        iris_horizontal_offset=0.1,
        iris_vertical_offset=-0.05,
    )
    engine = LocalVisionEngine(landmark_detector=lambda b: obs)
    app = create_app(Settings(vision_enabled=True), movement=engine)
    client = TestClient(app)
    r = client.post(
        "/vision/movement",
        json={"frame_base64": _tiny_jpeg_b64(), "camera_consent": True},
    )
    assert r.status_code == 200
    body = r.json()
    assert body.get("biometric_identity_stored") is False
    assert body.get("frame_retained") is False or body.get("frames_retained") is False
    # Must not claim emotion / identity
    assert "embedding" not in body
    assert "identity" not in str(body).lower() or "biometric_identity_stored" in body


def test_requirements_vision_lists_runtime_deps():
    text = open("requirements-vision.txt").read().lower()
    assert "mediapipe" in text
    assert "opencv" in text
    assert "numpy" in text
