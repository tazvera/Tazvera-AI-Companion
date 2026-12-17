import base64

import pytest

from fastapi.testclient import TestClient

from avatar import PERSONA_PROFILES, map_movement_to_avatar_state, select_adaptive_persona
from config import Settings
from main import create_app
from vision_cues import FacialLandmarksObservation, LocalVisionEngine


SAMPLE = {
    "eye_movement": {"state": "gaze_left", "confidence": 0.9},
    "lip_movement": {"state": "speaking_or_moving", "confidence": 0.88},
    "eyebrow_movement": {"state": "furrowed", "confidence": 0.85},
    "head_movement": {"state": "turned_right", "confidence": 0.86},
    "iris_horizontal_offset": -0.45,
    "iris_vertical_offset": 0.05,
}


def client() -> TestClient:
    return TestClient(create_app(Settings()))


# --- mapping ---------------------------------------------------------------


def test_cues_become_avatar_parameters():
    state = map_movement_to_avatar_state(SAMPLE)

    # A furrowed brow is a movement, not a mood: the persona stays neutral.
    assert state.persona == "alpha"
    assert state.eye_gaze_x == -0.45
    assert state.eye_gaze_y == 0.05
    assert state.mouth_open == 0.55          # speaking
    assert state.head_yaw == 0.35            # turned right
    assert state.local_only is True
    assert state.biometric_stored is False


def test_an_open_mouth_opens_the_avatar_mouth():
    assert map_movement_to_avatar_state({"lip_movement": {"state": "open"}}).mouth_open == 0.85


def test_a_blink_closes_the_eyes():
    state = map_movement_to_avatar_state({"eye_movement": {"state": "blink_or_closed"}})

    assert state.eye_blink == 1.0


def test_a_raised_brow_raises_the_avatar_brow():
    assert map_movement_to_avatar_state({"eyebrow_movement": {"state": "raised"}}).brow_raise == 0.75


def test_an_empty_payload_is_neutral():
    state = map_movement_to_avatar_state({})

    assert state.eye_gaze_x == 0.0
    assert state.mouth_open == 0.0
    assert state.head_yaw == 0.0
    assert state.persona == "alpha"


def test_an_explicit_persona_wins():
    for name in PERSONA_PROFILES:
        assert select_adaptive_persona(SAMPLE, user_choice=name) == name


def test_an_unknown_persona_falls_back_to_the_neutral_one():
    """No persona is inferred from the face, so the fallback is the default."""
    assert select_adaptive_persona(SAMPLE, user_choice="nobody") == "alpha"
    assert select_adaptive_persona({}, user_choice="auto") == "alpha"


def test_gaze_outside_the_unit_range_is_refused():
    """The mapping validates as well as the API: it no longer clamps quietly."""
    with pytest.raises(ValueError):
        map_movement_to_avatar_state({"iris_horizontal_offset": 5.0})

    assert map_movement_to_avatar_state({"iris_horizontal_offset": 0.4}).eye_gaze_x == 0.4


# --- endpoint --------------------------------------------------------------


def test_the_endpoint_maps_a_movement_payload():
    body = client().post("/avatar/state", json={"movement": SAMPLE}).json()

    assert body["persona"] == "alpha"
    assert body["mouth_open"] == 0.55
    assert body["biometric_stored"] is False


def test_the_endpoint_needs_movement_or_a_frame():
    response = client().post("/avatar/state", json={})

    assert response.status_code == 422
    assert "either movement or frame_base64" in response.json()["detail"]


def test_a_frame_without_consent_is_refused():
    app = create_app(
        Settings(vision_enabled=True),
        movement=LocalVisionEngine(
            landmark_detector=lambda b: FacialLandmarksObservation(face_detected=True)
        ),
    )

    response = TestClient(app).post(
        "/avatar/state",
        json={"frame_base64": base64.b64encode(b"frame").decode("ascii")},
    )

    assert response.status_code == 403


def test_a_frame_becomes_avatar_parameters():
    app = create_app(
        Settings(vision_enabled=True),
        movement=LocalVisionEngine(
            landmark_detector=lambda b: FacialLandmarksObservation(face_detected=True)
        ),
    )

    response = TestClient(app).post(
        "/avatar/state",
        json={
            "frame_base64": base64.b64encode(b"frame").decode("ascii"),
            "camera_consent": True,
        },
    )

    assert response.status_code == 200
    assert "eye_gaze_x" in response.json()
    assert response.json()["local_only"] is True


def test_a_frame_is_refused_when_vision_is_off():
    response = client().post(
        "/avatar/state",
        json={"frame_base64": base64.b64encode(b"frame").decode("ascii")},
    )

    assert response.status_code == 503


def test_the_endpoint_respects_the_client_key():
    locked = TestClient(create_app(Settings(client_api_key="s3cret")))

    assert locked.post("/avatar/state", json={"movement": SAMPLE}).status_code == 401


def test_a_false_offset_is_refused_not_treated_as_zero():
    """Regression: ``value or 0.0`` silently turned False into a neutral gaze."""
    with pytest.raises(ValueError):
        map_movement_to_avatar_state({"iris_horizontal_offset": False})


def test_an_absent_cue_is_unknown_not_invalid():
    """A missing cue means "not measured"; only a present, bad one is an error."""
    state = map_movement_to_avatar_state({"eye_movement": {"state": "gaze_left"}})

    assert state.mouth_open == 0.0
    assert state.eye_gaze_x == 0.0
