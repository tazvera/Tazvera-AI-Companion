"""What this machine can actually do, checked rather than assumed.

Every feature in this project degrades honestly when something is missing, and
this is the one place that says what is missing. Nothing here changes state and
nothing here is optimistic: a capability is reported true only when the thing it
needs is present right now.
"""

import importlib.util
import shutil
from pathlib import Path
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
        # The semantic layer is reported as it is, not as it could be: a model
        # that is not on disk means not ready, and nothing is downloaded to fix it.
        "semantic_memory": {
            "enabled": settings.memory_semantic_enabled,
            "mode": settings.memory_semantic_mode,
            "model_path": settings.memory_embedding_model_path or None,
            "model_present": bool(
                settings.memory_embedding_model_path
                and Path(settings.memory_embedding_model_path).exists()
            ),
            "ready": bool(
                settings.memory_semantic_enabled
                and settings.memory_embedding_model_path
                and Path(settings.memory_embedding_model_path).exists()
                and _module_present("sentence_transformers")
            ),
        },
        "voice": {
            "enabled": settings.voice_enabled,
            "speech_to_text": speech_in,
            "text_to_speech": speech_out,
        },
        "vision": {
            "enabled": settings.vision_enabled,
            "local_backend": vision_backend,
            # Presence cues and "what is in front of me" are different things,
            # and only the second one needs a vision model.
            "model": settings.vision_model or None,
            "can_describe": bool(settings.vision_enabled and settings.vision_model),
        },
        "avatar": _avatar_state(),
        "chain": {
            "rpc": settings.chain_rpc_url,
        },
        "limits": {
            "rate_limit_requests": settings.rate_limit_requests,
            "rate_limit_window_seconds": settings.rate_limit_window_seconds,
            "max_request_bytes": settings.max_request_bytes,
        },
    }


MODEL_DIR = Path(__file__).resolve().parent / "static" / "avatar3d" / "models"
MODEL_NAMES = ("avatar.glb", "avatar.vrm")


def _avatar_state() -> dict[str, Any]:
    """Which avatar files are actually on disk right now.

    The page can only show a model that exists, so this says plainly whether
    one does — and which name it was found under.
    """
    found = [name for name in MODEL_NAMES if (MODEL_DIR / name).is_file()]

    return {
        "model_present": bool(found),
        "model_file": found[0] if found else None,
        "accepted_names": list(MODEL_NAMES),
    }
