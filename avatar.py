"""Turn movement cues into avatar parameters.

Ported from the 2050 avatar pack. The point is narrow: a movement payload from
``/vision/movement`` becomes a small set of numbers an avatar can animate
(gaze, blink, mouth, brow, head). Nothing here renders, stores or identifies
anyone — it is a mapping, and the result says so.

The persona is a presentation choice, not a personality claim: it changes how
the avatar looks, not what the companion knows.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict, Mapping


PERSONA_PROFILES: Dict[str, Dict[str, str]] = {
    "alpha": {"id": "alpha", "label": "Bhau", "tone": "warm_brotherly"},
    "beta": {"id": "beta", "label": "Tai", "tone": "attentive_guide"},
    "gamma": {"id": "gamma", "label": "Guru", "tone": "wise_mentor"},
    "delta": {"id": "delta", "label": "Mitra", "tone": "dynamic_peer"},
}


@dataclass(frozen=True)
class AvatarRenderState:
    persona: str
    eye_gaze_x: float
    eye_gaze_y: float
    eye_blink: float
    mouth_open: float
    brow_raise: float
    head_yaw: float
    head_pitch: float
    local_only: bool = True
    biometric_stored: bool = False
    personality_inferred: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


SUPPORTED_PERSONAS = tuple(PERSONA_PROFILES)

ALLOWED_EYE_STATES = frozenset(
    {
        "open_steady", "blink_or_closed", "gaze_left", "gaze_right",
        "gaze_up", "gaze_down", "unknown",
    }
)
ALLOWED_LIP_STATES = frozenset({"still", "speaking_or_moving", "open", "unknown"})
ALLOWED_EYEBROW_STATES = frozenset({"neutral", "raised", "furrowed", "unknown"})
ALLOWED_HEAD_STATES = frozenset(
    {
        "centered", "turned_left", "turned_right", "tilted_up", "tilted_down",
        "moving", "unknown",
    }
)

# Presentation skins. Persona is a tone label; visual_style is how the face
# looks. robot_2050 is the companion face: a futuristic visor, not a human 3D
# likeness and not a Ready Player Me head.
VISUAL_STYLES: Dict[str, Dict[str, str]] = {
    "robot_2050": {
        "id": "robot_2050",
        "label": "Tazvera 2050",
        "renderer": "robot2050",
        "path": "/static/robot2050/",
        "description": "Futuristic robot visor face, no human skin",
    },
    "avatar3d_model": {
        "id": "avatar3d_model",
        "label": "User GLB/VRM",
        "renderer": "avatar3d",
        "path": "/static/avatar3d/",
        "description": "Optional local GLB/VRM when the user supplies a model",
    },
}

DEFAULT_VISUAL_STYLE = "robot_2050"

DEFAULT_PERSONA = "alpha"


def validate_persona(value: Any) -> str:
    """Return a supported persona, or raise.

    ``auto`` is a request meaning "no choice", not a persona, so it is refused
    here; the caller resolves it to the default before asking for a look.
    """
    if not isinstance(value, str):
        raise ValueError("persona must be a string.")

    choice = value.strip().lower()

    if choice not in SUPPORTED_PERSONAS:
        raise ValueError(
            f"persona must be one of {', '.join(SUPPORTED_PERSONAS)}."
        )

    return choice


def _check_number(value: Any, low: float, high: float, name: str) -> float:
    """A real, finite number in range. Bools, strings, NaN and inf are refused."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number.")

    if math.isnan(value) or math.isinf(value):
        raise ValueError(f"{name} must be finite.")

    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}.")

    return float(value)


def _check_cue(payload: Mapping[str, Any], field: str, allowed: frozenset[str]) -> str:
    """Validate one cue if present; a missing cue means "unknown", not invalid."""
    cue = payload.get(field)

    if cue is None:
        return "unknown"

    if not isinstance(cue, Mapping):
        raise ValueError(f"{field} must be an object.")

    state = cue.get("state", "unknown")

    if state not in allowed:
        raise ValueError(f"{field}.state is not a known state.")

    if "confidence" in cue:
        _check_number(cue["confidence"], 0.0, 1.0, f"{field}.confidence")

    return state


def select_adaptive_persona(
    movement_payload: Mapping[str, Any], user_choice: str = "auto"
) -> str:
    """Return the persona the user chose, or the neutral default.

    A furrowed brow is a movement, not a mood, so no persona is inferred from
    the face: guessing a tone and presenting it back would be a claim the
    system cannot support. ``movement_payload`` is accepted to keep the
    signature stable and is deliberately unused.
    """
    choice = (user_choice or "auto").strip().lower()

    if choice in PERSONA_PROFILES:
        return choice

    return DEFAULT_PERSONA


def map_movement_to_avatar_state(
    movement_payload: Mapping[str, Any],
    user_choice: str | None = None,
    persona: str | None = None,
) -> AvatarRenderState:
    """Map validated cues to avatar parameters.

    ``persona`` is the newer spelling; ``user_choice`` is kept so existing
    callers keep working. Bad input raises ``ValueError`` here as well as at
    the API boundary, because this function is public too.
    """
    if movement_payload is None or not isinstance(movement_payload, Mapping):
        raise ValueError("movement must be an object.")

    choice = persona if persona is not None else (user_choice or "auto")
    persona_id = select_adaptive_persona(movement_payload, user_choice=choice)

    eye_state = _check_cue(movement_payload, "eye_movement", ALLOWED_EYE_STATES)
    lip_state = _check_cue(movement_payload, "lip_movement", ALLOWED_LIP_STATES)
    brow_state = _check_cue(movement_payload, "eyebrow_movement", ALLOWED_EYEBROW_STATES)
    head_state = _check_cue(movement_payload, "head_movement", ALLOWED_HEAD_STATES)

    # An absent offset means "not measured"; anything present is validated.
    # (``value or 0.0`` would have swallowed False and 0.0 alike.)
    raw_h = movement_payload.get("iris_horizontal_offset")
    raw_v = movement_payload.get("iris_vertical_offset")
    hx = 0.0 if raw_h is None else _check_number(raw_h, -1.0, 1.0, "iris_horizontal_offset")
    vy = 0.0 if raw_v is None else _check_number(raw_v, -1.0, 1.0, "iris_vertical_offset")
    blink = 1.0 if eye_state == "blink_or_closed" else 0.0

    mouth_open = 0.0
    if lip_state == "open":
        mouth_open = 0.85
    elif lip_state == "speaking_or_moving":
        mouth_open = 0.55

    brow_raise = 0.0
    if brow_state == "raised":
        brow_raise = 0.75
    elif brow_state == "furrowed":
        brow_raise = -0.5

    head_yaw = -0.35 if head_state == "turned_left" else (0.35 if head_state == "turned_right" else 0.0)
    head_pitch = -0.3 if head_state == "tilted_up" else (0.3 if head_state == "tilted_down" else 0.0)

    return AvatarRenderState(
        persona=persona_id,
        eye_gaze_x=round(max(-1.0, min(1.0, hx)), 4),
        eye_gaze_y=round(max(-1.0, min(1.0, vy)), 4),
        eye_blink=blink,
        mouth_open=mouth_open,
        brow_raise=brow_raise,
        head_yaw=head_yaw,
        head_pitch=head_pitch,
    )
