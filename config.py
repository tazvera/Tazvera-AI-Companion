
import os
from dataclasses import dataclass, field
from collections.abc import Mapping


@dataclass(frozen=True)
class Settings:
    ai_provider: str = "none"
    ai_api_key: str = field(default="", repr=False)
    ai_model: str = ""
    memory_enabled: bool = False
    voice_enabled: bool = False


def _read_bool(value: str, name: str) -> bool:
    normalized = value.strip().lower()

    if normalized in {"true", "1", "yes", "on"}:
        return True

    if normalized in {"false", "0", "no", "off", ""}:
        return False

    raise ValueError(f"Invalid boolean value for {name}")


def load_settings(
    environ: Mapping[str, str] | None = None,
) -> Settings:
    source = os.environ if environ is None else environ

    provider = source.get("AI_PROVIDER", "none").strip().lower()
    if not provider:
        provider = "none"

    return Settings(
        ai_provider=provider,
        ai_api_key=source.get("AI_API_KEY", ""),
        ai_model=source.get("AI_MODEL", ""),
        memory_enabled=_read_bool(
            source.get("MEMORY_ENABLED", "false"),
            "MEMORY_ENABLED",
        ),
        voice_enabled=_read_bool(
            source.get("VOICE_ENABLED", "false"),
            "VOICE_ENABLED",
        ),
    )
