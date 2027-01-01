import pytest
from vision_cues import (
    FacialLandmarksObservation, LocalVisionEngine,
    build_observation_from_mediapipe_landmarks,
    extract_iris_offsets_from_landmarks,
)

class Point:
    def __init__(self, x=.5, y=.5): self.x, self.y = x, y

def face_points():
    points = [Point() for _ in range(478)]
    points[33], points[133], points[159], points[145] = Point(.4,.5), Point(.48,.5), Point(.44,.47), Point(.44,.53)
    points[362], points[263], points[386], points[374] = Point(.52,.5), Point(.6,.5), Point(.56,.47), Point(.56,.53)
    for i in (468,469,470,471,472): points[i] = Point(.44,.5)
    for i in (473,474,475,476,477): points[i] = Point(.56,.5)
    return points

@pytest.mark.parametrize("offset", [-.8, -.4, 0, .4, .8])
def test_horizontal_iris_offset_is_bounded(offset):
    points = face_points()
    for i in (468,469,470,471,472): points[i] = Point(.44 + offset*.04,.5)
    for i in (473,474,475,476,477): points[i] = Point(.56 + offset*.04,.5)
    horizontal, vertical = extract_iris_offsets_from_landmarks(points)
    assert horizontal is not None
    assert -1 <= horizontal <= 1
    assert vertical is not None
    assert -1 <= vertical <= 1

@pytest.mark.parametrize("count", [0, 1, 10, 100, 467])
def test_insufficient_landmarks_do_not_claim_face(count):
    observation = build_observation_from_mediapipe_landmarks([Point()] * count)
    assert observation.face_detected is False
    assert observation.face_count == 0

def test_presence_only_observation_keeps_motion_unknown():
    engine = LocalVisionEngine(landmark_detector=lambda _: FacialLandmarksObservation(face_detected=True, face_count=1))
    result, _ = engine.analyze_frame(b"frame", camera_consent=True)
    assert result.face_detected is True
    assert result.eye_movement.state == "unknown"
    assert result.lip_movement.state == "unknown"
    assert result.eyebrow_movement.state == "unknown"
    assert result.head_movement.state == "unknown"

def test_camera_consent_is_required():
    engine = LocalVisionEngine(landmark_detector=lambda _: FacialLandmarksObservation(face_detected=True))
    with pytest.raises(Exception):
        engine.analyze_frame(b"frame", camera_consent=False)

def test_empty_frame_is_rejected():
    engine = LocalVisionEngine(landmark_detector=lambda _: FacialLandmarksObservation(face_detected=True))
    with pytest.raises(ValueError):
        engine.analyze_frame(b"", camera_consent=True)

@pytest.mark.parametrize("frames", [[], [b""], [b"1", b"2", b"3", b"4", b"5"]])
def test_invalid_sequence_sizes_are_rejected(frames):
    engine = LocalVisionEngine(landmark_detector=lambda _: FacialLandmarksObservation(face_detected=True), max_sequence_frames=4)
    with pytest.raises(ValueError):
        engine.analyze_sequence(frames, camera_consent=True)

def test_sequence_does_not_retain_frame_payloads():
    engine = LocalVisionEngine(landmark_detector=lambda _: FacialLandmarksObservation(face_detected=True), max_sequence_frames=4)
    summary = engine.analyze_sequence([b"frame-a", b"frame-b"], camera_consent=True)
    assert summary["frames_retained"] is False
    assert summary["biometric_identity_stored"] is False
