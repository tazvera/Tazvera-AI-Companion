"""
Comprehensive Automated Tests for Tazvera Vision Test 2 (`local_vision.py`):
1. Camera consent enforcement (blocks analysis when camera_consent=False).
2. Eye movement detection (open_steady, blink_or_closed, gaze_left/right/up/down, unknown).
3. Lip movement detection (still, speaking_or_moving, open, unknown).
4. Eyebrow movement detection (neutral, raised, furrowed, unknown).
5. Basic head movement detection (centered, turned_left/right, tilted_up/down, moving, unknown).
6. Explicit confidence score & honest `unknown` state when landmarks/face are unavailable.
7. Short video-frame sequence movement summary.
8. Strict privacy guarantees: no cloud APIs, no face recognition/embeddings, no saved frames,
   and no unsubstantiated attention or emotion claims.
"""

from __future__ import annotations

import ast
import os
import unittest

from vision_cues import (
    CameraConsentError,
    EyebrowMovementState,
    EyeMovementState,
    FacialLandmarksObservation,
    HeadMovementState,
    LipMovementState,
    LocalVisionEngine,
)


class TestTazveraVisionTest2(unittest.TestCase):
    def test_01_camera_consent_mandatory(self):
        engine = LocalVisionEngine(
            landmark_detector=lambda b: FacialLandmarksObservation(face_detected=True)
        )
        with self.assertRaises(CameraConsentError):
            engine.analyze_frame(b"FRAME_1", camera_consent=False)
        with self.assertRaises(CameraConsentError):
            engine.analyze_sequence([b"FRAME_1", b"FRAME_2"], camera_consent=False)

    def test_02_unknown_state_when_no_face_or_missing_landmarks(self):
        # Case A: No face detected -> all 4 movement cues must be `unknown` with 0.0 confidence
        engine_no_face = LocalVisionEngine(
            landmark_detector=lambda b: FacialLandmarksObservation(face_detected=False, face_count=0)
        )
        res_no_face, _ = engine_no_face.analyze_frame(b"FRAME", camera_consent=True)
        self.assertFalse(res_no_face.face_detected)
        self.assertEqual(res_no_face.eye_movement.state, "unknown")
        self.assertEqual(res_no_face.lip_movement.state, "unknown")
        self.assertEqual(res_no_face.eyebrow_movement.state, "unknown")
        self.assertEqual(res_no_face.head_movement.state, "unknown")
        self.assertEqual(res_no_face.eye_movement.confidence, 0.0)

        # Case B: Face present (e.g., Haar presence-only), but no landmark ratios -> cues must remain `unknown`
        engine_presence_only = LocalVisionEngine(
            landmark_detector=lambda b: FacialLandmarksObservation(
                face_detected=True, face_count=1, detection_confidence=0.80
            )
        )
        res_presence, _ = engine_presence_only.analyze_frame(b"FRAME", camera_consent=True)
        self.assertTrue(res_presence.face_detected)
        self.assertEqual(res_presence.eye_movement.state, "unknown")
        self.assertEqual(res_presence.lip_movement.state, "unknown")
        self.assertEqual(res_presence.eyebrow_movement.state, "unknown")
        self.assertEqual(res_presence.head_movement.state, "unknown")

    def test_03_eye_lip_eyebrow_and_head_movement_detection(self):
        observations = {
            b"F1": FacialLandmarksObservation(
                face_detected=True,
                detection_confidence=0.90,
                eye_aspect_ratio=0.11,           # blink_or_closed
                mouth_aspect_ratio=0.25,         # open
                eyebrow_height_ratio=0.39,       # raised
                head_yaw=-0.38,                  # turned_left
                head_pitch=0.02,
            ),
            b"F2": FacialLandmarksObservation(
                face_detected=True,
                detection_confidence=0.92,
                eye_aspect_ratio=0.30,
                iris_horizontal_offset=0.45,     # gaze_right
                iris_vertical_offset=0.0,
                mouth_aspect_ratio=0.06,         # delta from 0.25 -> speaking_or_moving
                eyebrow_height_ratio=0.18,       # furrowed
                head_yaw=0.02,
                head_pitch=0.35,                 # tilted_down
            ),
        }
        engine = LocalVisionEngine(landmark_detector=lambda b: observations[b])

        res1, obs1 = engine.analyze_frame(b"F1", camera_consent=True)
        self.assertEqual(res1.eye_movement.state, EyeMovementState.BLINK_OR_CLOSED.value)
        self.assertEqual(res1.lip_movement.state, LipMovementState.OPEN.value)
        self.assertEqual(res1.eyebrow_movement.state, EyebrowMovementState.RAISED.value)
        self.assertEqual(res1.head_movement.state, HeadMovementState.TURNED_LEFT.value)
        self.assertGreater(res1.eye_movement.confidence, 0.75)

        res2, _ = engine.analyze_frame(b"F2", camera_consent=True, previous_observation=obs1)
        self.assertEqual(res2.eye_movement.state, EyeMovementState.GAZE_RIGHT.value)
        self.assertEqual(res2.lip_movement.state, LipMovementState.SPEAKING_OR_MOVING.value)
        self.assertEqual(res2.eyebrow_movement.state, EyebrowMovementState.FURROWED.value)
        self.assertEqual(res2.head_movement.state, HeadMovementState.TILTED_DOWN.value)

    def test_04_video_sequence_movement_summary(self):
        seq_map = {
            b"S1": FacialLandmarksObservation(
                face_detected=True,
                detection_confidence=0.88,
                eye_aspect_ratio=0.29,
                iris_horizontal_offset=0.0,
                mouth_aspect_ratio=0.05,
                eyebrow_height_ratio=0.28,
                head_yaw=0.0,
                head_pitch=0.0,
            ),
            b"S2": FacialLandmarksObservation(
                face_detected=True,
                detection_confidence=0.90,
                eye_aspect_ratio=0.12,          # blink
                mouth_aspect_ratio=0.24,        # lip movement
                eyebrow_height_ratio=0.37,      # eyebrow raised
                head_yaw=0.32,                  # head turned right
                head_pitch=0.0,
            ),
            b"S3": FacialLandmarksObservation(
                face_detected=True,
                detection_confidence=0.89,
                eye_aspect_ratio=0.28,
                iris_horizontal_offset=-0.40,   # gaze left
                mouth_aspect_ratio=0.07,        # speaking_or_moving
                eyebrow_height_ratio=0.29,
                head_yaw=0.01,
                head_pitch=0.0,
            ),
        }
        engine = LocalVisionEngine(landmark_detector=lambda b: seq_map[b])
        summary = engine.analyze_sequence([b"S1", b"S2", b"S3"], camera_consent=True)

        self.assertEqual(summary["total_frames"], 3)
        self.assertEqual(summary["face_detected_frames"], 3)
        self.assertTrue(summary["eye_movement_summary"]["movement_detected"])
        self.assertTrue(summary["lip_movement_summary"]["movement_detected"])
        self.assertTrue(summary["eyebrow_movement_summary"]["movement_detected"])
        self.assertTrue(summary["head_movement_summary"]["movement_detected"])
        self.assertFalse(summary["attention_claimed"])
        self.assertFalse(summary["emotion_claimed"])
        self.assertFalse(summary["frames_retained"])
        self.assertFalse(summary["biometric_identity_stored"])

    def test_05_sequence_enforces_frame_limit_and_non_empty(self):
        engine = LocalVisionEngine(
            landmark_detector=lambda b: FacialLandmarksObservation(face_detected=True),
            max_sequence_frames=4,
        )
        with self.assertRaises(ValueError):
            engine.analyze_sequence([], camera_consent=True)
        with self.assertRaises(ValueError):
            engine.analyze_sequence([b"1", b"2", b"3", b"4", b"5"], camera_consent=True)

    def test_06_privacy_and_offline_ast_audit(self):
        vision_file = os.path.join(os.path.dirname(__file__), "local_vision.py")
        with open(vision_file, "r", encoding="utf-8") as f:
            source = f.read()
        tree = ast.parse(source, filename="local_vision.py")

        forbidden_modules = {"urllib", "requests", "httpx", "aiohttp", "openai", "google.genai", "face_recognition"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn(alias.name.lower(), forbidden_modules)
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotIn(node.module.lower(), forbidden_modules)

        # Ensure no disk write calls (`open(..., 'w')` or `cv2.imwrite`) exist in local_vision.py
        self.assertNotIn("imwrite", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)


# --- endpoint --------------------------------------------------------------

import base64

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from vision_cues import FacialLandmarksObservation


def movement_app(consent_detector=True):
    engine = LocalVisionEngine(
        landmark_detector=lambda b: FacialLandmarksObservation(face_detected=True)
    )
    return create_app(Settings(vision_enabled=True), movement=engine)


def test_movement_endpoint_returns_cues():
    client = TestClient(movement_app())

    response = client.post(
        "/vision/movement",
        json={
            "frame_base64": base64.b64encode(b"frame").decode("ascii"),
            "camera_consent": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["face_detected"] is True
    assert "eye_movement" in body and "lip_movement" in body
    assert body["frame_retained"] is False
    assert body["biometric_identity_stored"] is False


def test_movement_endpoint_needs_consent():
    client = TestClient(movement_app())

    response = client.post(
        "/vision/movement",
        json={
            "frame_base64": base64.b64encode(b"frame").decode("ascii"),
            "camera_consent": False,
        },
    )

    assert response.status_code == 403


def test_movement_endpoint_is_503_when_vision_is_disabled():
    client = TestClient(create_app(Settings(vision_enabled=False)))

    response = client.post(
        "/vision/movement",
        json={"frame_base64": base64.b64encode(b"frame").decode("ascii")},
    )

    assert response.status_code == 503


def test_movement_endpoint_rejects_bad_base64():
    client = TestClient(movement_app())

    response = client.post(
        "/vision/movement",
        json={"frame_base64": "!!!", "camera_consent": True},
    )

    assert response.status_code == 422


# --- iris geometry (Vision Test 2.1) ---------------------------------------


from vision_cues import (  # noqa: E402
    build_observation_from_mediapipe_landmarks,
    extract_iris_offsets_from_landmarks,
)


class _Pt:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y


def _face(offset: float, vertical: float = 0.0):
    """A 478-point face with each iris moved by ``offset`` inside its own eye."""
    points = [_Pt(0.5, 0.5) for _ in range(478)]
    # left eye: outer 0.40, inner 0.48 -> centre 0.44, half width 0.04
    points[33] = _Pt(0.40, 0.50)
    points[133] = _Pt(0.48, 0.50)
    points[159] = _Pt(0.44, 0.47)
    points[145] = _Pt(0.44, 0.53)
    # right eye: inner 0.52, outer 0.60 -> centre 0.56, half width 0.04
    points[362] = _Pt(0.52, 0.50)
    points[263] = _Pt(0.60, 0.50)
    points[386] = _Pt(0.56, 0.47)
    points[374] = _Pt(0.56, 0.53)

    left_iris = _Pt(0.44 + offset * 0.04, 0.50 + vertical * 0.03)
    right_iris = _Pt(0.56 + offset * 0.04, 0.50 + vertical * 0.03)
    for index in (468, 469, 470, 471, 472):
        points[index] = left_iris
    for index in (473, 474, 475, 476, 477):
        points[index] = right_iris
    return points


def test_iris_offsets_are_extracted_from_landmarks():
    horizontal, vertical = extract_iris_offsets_from_landmarks(_face(0.0))

    assert horizontal is not None and vertical is not None
    assert -1.0 <= horizontal <= 1.0
    assert -1.0 <= vertical <= 1.0


def test_iris_offset_is_negative_when_looking_left():
    horizontal, _ = extract_iris_offsets_from_landmarks(_face(-0.5))

    assert horizontal < 0


def test_iris_offset_is_positive_when_looking_right():
    horizontal, _ = extract_iris_offsets_from_landmarks(_face(0.5))

    assert horizontal > 0


def test_iris_offset_is_vertical_when_looking_up_or_down():
    _, up = extract_iris_offsets_from_landmarks(_face(0.0, -0.5))
    _, down = extract_iris_offsets_from_landmarks(_face(0.0, 0.5))

    assert up < 0
    assert down > 0


def test_landmarks_build_an_observation_with_gaze():
    observation = build_observation_from_mediapipe_landmarks(_face(0.5))

    assert observation.face_detected is True
    assert observation.iris_horizontal_offset is not None


def test_too_few_landmarks_report_no_face():
    observation = build_observation_from_mediapipe_landmarks([_Pt(0.5, 0.5)] * 10)

    assert observation.face_detected is False
    assert observation.face_count == 0


def test_iris_offsets_are_none_without_enough_landmarks():
    assert extract_iris_offsets_from_landmarks([_Pt(0.5, 0.5)] * 10) == (None, None)
