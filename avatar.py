"""Turn movement cues into avatar parameters.

Ported from the 2050 avatar pack. The point is narrow: a movement payload from
``/vision/movement`` becomes a small set of numbers an avatar can animate
(gaze, blink, mouth, brow, head). Nothing here renders, stores or identifies
anyone — it is a mapping, and the result says so.

The persona is a presentation choice, not a personality claim: it changes how
the avatar looks, not what the companion knows.
"""

from __future__ import annotations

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


DEFAULT_PERSONA = "alpha"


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
    user_choice: str = "auto",
) -> AvatarRenderState:
    persona = select_adaptive_persona(movement_payload, user_choice=user_choice)
    eye_state = (movement_payload.get("eye_movement") or {}).get("state", "unknown")
    lip_state = (movement_payload.get("lip_movement") or {}).get("state", "unknown")
    brow_state = (movement_payload.get("eyebrow_movement") or {}).get("state", "unknown")
    head_state = (movement_payload.get("head_movement") or {}).get("state", "unknown")

    hx = float(movement_payload.get("iris_horizontal_offset") or 0.0)
    vy = float(movement_payload.get("iris_vertical_offset") or 0.0)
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
        persona=persona,
        eye_gaze_x=round(max(-1.0, min(1.0, hx)), 4),
        eye_gaze_y=round(max(-1.0, min(1.0, vy)), 4),
        eye_blink=blink,
        mouth_open=mouth_open,
        brow_raise=brow_raise,
        head_yaw=head_yaw,
        head_pitch=head_pitch,
    )
