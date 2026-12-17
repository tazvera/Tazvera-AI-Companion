"""What this machine can actually do, checked rather than assumed.

Every feature in this project degrades honestly when something is missing, and
this is the one place that says what is missing. Nothing here changes state and
nothing here is optimistic: a capability is reported true only when the thing it
needs is present right now.
"""

import importlib.util
import shutil
from typing import Any

from config import Settings


def _module_present(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _binary_present(name: str) -> bool:
    return shutil.which(name) is not None


def describe(settings: Settings, provider_name: str) -> dict[str, Any]:
    """Return one honest snapshot of what is wired up and what is not."""
    vision_backend = _module_present("cv2") or _module_present("mediapipe")
    speech_in = _module_present("faster_whisper") or _binary_present("whisper-cli")
    speech_out = _binary_present("piper") or _binary_present("piper-tts")

    return {
        "brain": {
            "provider": provider_name,
            "model": settings.ai_model or None,
            "connected": provider_name != "none",
        },
        "memory": {
            "enabled": settings.memory_enabled,
            "ready": bool(settings.memory_enabled and settings.memory_encryption_key),
        },
        "voice": {
            "enabled": settings.voice_enabled,
            "speech_to_text": speech_in,
            "text_to_speech": speech_out,
        },
        "vision": {
            "enabled": settings.vision_enabled,
            "local_backend": vision_backend,
        },
        "chain": {
            "rpc": settings.chain_rpc_url,
        },
        "limits": {
            "rate_limit_requests": settings.rate_limit_requests,
            "rate_limit_window_seconds": settings.rate_limit_window_seconds,
            "max_request_bytes": settings.max_request_bytes,
        },
    }
