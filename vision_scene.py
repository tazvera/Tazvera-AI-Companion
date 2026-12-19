"""What the eyes last saw, kept in memory for a minute and nowhere else.

Describing a frame costs a model call, and a person usually asks two or three
questions about the same thing. Re-uploading the frame for each question is
wasteful and spreads the image around more than it needs to be.

This cache holds exactly one description, in memory, for a short time. It is
never written to disk, never added to a memory or a thread, and the person can
clear it with one call.
"""

import time
from dataclasses import dataclass, field

DEFAULT_SCENE_TTL_SECONDS = 60


@dataclass
class SceneCache:
    """One description, in memory, with an expiry."""

    ttl_seconds: int = DEFAULT_SCENE_TTL_SECONDS
    _text: str = ""
    _model: str = ""
    _seen_at: float = 0.0

    def keep(self, text: str, model: str, now: float | None = None) -> None:
        self._text = (text or "").strip()
        self._model = model
        self._seen_at = time.time() if now is None else now

    def get(self, now: float | None = None) -> dict | None:
        """The description if it is still fresh, otherwise nothing."""
        if not self._text:
            return None

        current = time.time() if now is None else now
        age = current - self._seen_at
        if age > self.ttl_seconds:
            self.forget()
            return None

        return {
            "text": self._text,
            "model": self._model,
            "age_seconds": round(age, 1),
            "expires_in": round(self.ttl_seconds - age, 1),
        }

    def forget(self) -> None:
        self._text = ""
        self._model = ""
        self._seen_at = 0.0

    @property
    def has_scene(self) -> bool:
        return bool(self._text)


def scene_status(config, backend_present: bool, cache: SceneCache | None = None) -> dict:
    """Why the eyes can or cannot describe, in one place.

    Three separate things have to be true, and saying which one is missing is
    more useful than a single boolean.
    """
    model = (getattr(config, "vision_model", "") or "").strip()
    enabled = bool(getattr(config, "vision_enabled", False))

    reasons = []
    if not enabled:
        reasons.append("Vision is off: set VISION_ENABLED=true.")
    if not model:
        reasons.append(
            "No vision model is configured: pull one locally and set VISION_MODEL."
        )

    cached = cache.get() if cache is not None else None

    return {
        "enabled": enabled,
        "backend_present": backend_present,
        "model": model or None,
        "can_describe": bool(enabled and model),
        "reasons": reasons,
        "last_scene": cached,
    }
