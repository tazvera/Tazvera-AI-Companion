"""Validation and limits for /avatar/state.

Written before the fix: every test here fails on the previous behaviour, where
the movement payload was passed straight through to the mapping.
"""

import base64
import json

import pytest
from fastapi.testclient import TestClient

from avatar import PERSONA_PROFILES, map_movement_to_avatar_state
from config import Settings
from main import create_app


def client(**settings) -> TestClient:
    return TestClient(create_app(Settings(**settings)))


GOOD = {
    "eye_movement": {"state": "gaze_left", "confidence": 0.9},
    "lip_movement": {"state": "open", "confidence": 0.8},
    "eyebrow_movement": {"state": "raised", "confidence": 0.7},
    "head_movement": {"state": "turned_right", "confidence": 0.86},
    "iris_horizontal_offset": -0.45,
    "iris_vertical_offset": 0.05,
}


# --- 1. per-route body cap and rate limit ---------------------------------


def test_avatar_body_over_the_vision_cap_is_413():
    api = client(vision_max_bytes=2_000, max_request_bytes=1_000)

    response = api.post(
        "/avatar/state",
        json={"movement": GOOD, "frame_base64": base64.b64encode(b"x" * 20_000).decode("ascii")},
    )

    assert response.status_code == 413


def test_avatar_route_is_rate_limited():
    api = client(rate_limit_requests=2)

    assert api.post("/avatar/state", json={"movement": GOOD}).status_code == 200
    assert api.post("/avatar/state", json={"movement": GOOD}).status_code == 200

    blocked = api.post("/avatar/state", json={"movement": GOOD})

    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1


# --- 2. payload validation -------------------------------------------------


@pytest.mark.parametrize(
    "movement",
    [
        "not a mapping",
        [1, 2, 3],
        42,
    ],
)
def test_a_non_mapping_movement_is_422(movement):
    assert client().post("/avatar/state", json={"movement": movement}).status_code == 422


@pytest.mark.parametrize(
    "cue",
    [
        "gaze_left",                      # not an object
        {"state": "sideways"},            # unknown state
        {"state": 123},                   # wrong type
        {"state": "gaze_left", "confidence": 1.5},   # out of range
        {"state": "gaze_left", "confidence": -0.1},
        {"state": "gaze_left", "confidence": "high"},
        {"state": "gaze_left", "confidence": True},
    ],
)
def test_a_malformed_eye_cue_is_422(cue):
    payload = dict(GOOD, eye_movement=cue)

    assert client().post("/avatar/state", json={"movement": payload}).status_code == 422


@pytest.mark.parametrize(
    "cue,state",
    [
        ("lip_movement", {"state": "smiling"}),
        ("eyebrow_movement", {"state": "angry"}),
        ("head_movement", {"state": "nodding"}),
    ],
)
def test_unknown_cue_states_are_422(cue, state):
    payload = dict(GOOD)
    payload[cue] = state

    assert client().post("/avatar/state", json={"movement": payload}).status_code == 422


@pytest.mark.parametrize("value", ["0.5", None, [], {}])
def test_a_non_numeric_iris_offset_is_422(value):
    payload = dict(GOOD, iris_horizontal_offset=value)

    assert client().post("/avatar/state", json={"movement": payload}).status_code == 422


@pytest.mark.parametrize("value", [5.0, -5.0, 1.2])
def test_an_out_of_range_iris_offset_is_422(value):
    payload = dict(GOOD, iris_vertical_offset=value)

    assert client().post("/avatar/state", json={"movement": payload}).status_code == 422


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_numbers_are_422_not_500(token):
    body = json.dumps({"movement": GOOD}).replace("0.05", token)

    response = client().post(
        "/avatar/state",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422


def test_an_unknown_extra_field_is_ignored_not_fatal():
    payload = dict(GOOD, something_new="ignored")

    assert client().post("/avatar/state", json={"movement": payload}).status_code == 200


# --- 3. persona ------------------------------------------------------------


@pytest.mark.parametrize("persona", list(PERSONA_PROFILES) + ["auto"])
def test_supported_personas_are_accepted(persona):
    body = client().post("/avatar/state", json={"movement": GOOD, "persona": persona}).json()

    assert body["persona"] in set(PERSONA_PROFILES) | {"auto"}
    assert body["persona"] != "auto"


@pytest.mark.parametrize("persona", ["boss", "ANGER", "", "gamma "])
def test_an_unsupported_persona_is_422(persona):
    response = client().post("/avatar/state", json={"movement": GOOD, "persona": persona})

    assert response.status_code == 422


def test_personality_is_never_inferred_from_facial_movement():
    """A furrowed brow is not a mood, and must not pick a persona."""
    furrowed = dict(GOOD, eyebrow_movement={"state": "furrowed", "confidence": 0.9})

    body = client().post("/avatar/state", json={"movement": furrowed}).json()

    assert body["persona"] == "alpha"
    assert map_movement_to_avatar_state(furrowed).persona == "alpha"


def test_an_explicit_persona_is_kept_as_chosen():
    body = client().post(
        "/avatar/state", json={"movement": GOOD, "persona": "delta"}
    ).json()

    assert body["persona"] == "delta"


# --- taken from the uploaded pack -----------------------------------------


def test_every_persona_is_kept_even_with_a_furrowed_brow():
    furrowed = dict(GOOD, eyebrow_movement={"state": "furrowed", "confidence": 0.95})

    for name in PERSONA_PROFILES:
        body = client().post(
            "/avatar/state", json={"movement": furrowed, "persona": name}
        ).json()
        assert body["persona"] == name
        assert body["personality_inferred"] is False


@pytest.mark.parametrize("value", [True, False])
def test_booleans_are_not_numbers(value):
    payload = dict(GOOD, iris_horizontal_offset=value)

    assert client().post("/avatar/state", json={"movement": payload}).status_code == 422


def test_the_response_states_that_no_personality_was_inferred():
    body = client().post("/avatar/state", json={"movement": GOOD}).json()

    assert body["personality_inferred"] is False
    assert body["biometric_stored"] is False
    assert body["local_only"] is True
