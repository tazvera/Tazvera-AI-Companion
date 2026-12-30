"""Application configuration for Tazvera AI Companion.

Security rules (see docs/SECURITY-ARCHITECTURE.md):
- Secrets come from the environment, never from source code.
- Safe defaults: no AI provider, no API key, memory and voice disabled.
- The API key is never printed in logs or in ``repr(Settings)``.
"""

import os
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

TRUE_VALUES = {"true", "1", "yes", "on"}
FALSE_VALUES = {"false", "0", "no", "off", ""}

DEFAULT_PROVIDER = "none"
DEFAULT_RATE_LIMIT_REQUESTS = 100
DEFAULT_RATE_LIMIT_WINDOW_SECONDS = 60
DEFAULT_MAX_REQUEST_BYTES = 65_536
DEFAULT_AI_TIMEOUT_SECONDS = 30
DEFAULT_AI_MAX_ATTEMPTS = 3
DEFAULT_AI_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_CHAIN_RPC_URL = "http://127.0.0.1:26657"
DEFAULT_VOICE_MAX_BYTES = 5 * 1024 * 1024
DEFAULT_VOICE_MAX_SECONDS = 60
DEFAULT_VISION_MAX_BYTES = 4 * 1024 * 1024
DEFAULT_VISION_MAX_SEQUENCE_FRAMES = 8
DEFAULT_MEMORY_DB_PATH = "tazvera_memory.db"
DEFAULT_MEMORY_SEMANTIC_THRESHOLD = 0.35


@dataclass(frozen=True)
class Settings:
    """Immutable application settings, loaded once at startup."""

    ai_provider: str = DEFAULT_PROVIDER
    ai_api_key: str = field(default="", repr=False)
    ai_model: str = ""
    memory_enabled: bool = False
    voice_enabled: bool = False
    vision_enabled: bool = False
    voice_max_bytes: int = DEFAULT_VOICE_MAX_BYTES
    voice_max_seconds: int = DEFAULT_VOICE_MAX_SECONDS
    vision_max_bytes: int = DEFAULT_VISION_MAX_BYTES
    # Empty means no vision model: /vision/describe answers 503, never downloads.
    vision_model: str = ""
    # How much context a small model can usefully read before it stops
    # following the instructions at the top.
    context_budget_chars: int = 2000
    vision_max_sequence_frames: int = DEFAULT_VISION_MAX_SEQUENCE_FRAMES
    rate_limit_requests: int = DEFAULT_RATE_LIMIT_REQUESTS
    rate_limit_window_seconds: int = DEFAULT_RATE_LIMIT_WINDOW_SECONDS
    max_request_bytes: int = DEFAULT_MAX_REQUEST_BYTES
    ai_timeout_seconds: int = DEFAULT_AI_TIMEOUT_SECONDS
    ai_max_attempts: int = DEFAULT_AI_MAX_ATTEMPTS
    ai_base_url: str = DEFAULT_AI_BASE_URL
    chain_rpc_url: str = DEFAULT_CHAIN_RPC_URL
    memory_db_path: str = DEFAULT_MEMORY_DB_PATH
    # Curated facts live in their own file, next to the memory database.
    knowledge_path: str = "knowledge.json"
    # The chain facts ship with the project; a fresh install should know them.
    ecosystem_seed: bool = True

    # Read-only wallet view. Empty means "not connected", and the route says so.
    wallet_read_url: str = ""
    wallet_address: str = ""
    wallet_net: str = "shardeum"

    # Give the model a short plan before it answers. A checklist, not hidden
    # thinking: the steps are ordinary and can be switched off.
    reasoning_plan_enabled: bool = True

    # One password for one machine. Off by default so a local run is unchanged.
    auth_required: bool = False
    auth_password_hash: str = ""
    auth_session_secret: str = ""
    memory_encryption_key: str = field(default="", repr=False)
    memory_semantic_enabled: bool = False
    memory_embedding_model_path: str = ""
    memory_semantic_threshold: float = DEFAULT_MEMORY_SEMANTIC_THRESHOLD
    # hybrid: vectors and words together; semantic: vectors only; lexical: words only.
    memory_semantic_mode: str = "hybrid"
    # A day's worth of memories. Past this, the day is full and it says so.
    memory_daily_max: int = 50
    client_api_key: str = field(default="", repr=False)


def _read_bool(value: str, name: str) -> bool:
    """Parse a boolean environment value, or raise for an unknown one.

    Failures are loud on purpose: a typo such as MEMORY_ENABLED=maybe must
    not silently enable or disable a privacy-relevant feature.
    """
    normalized = value.strip().lower()

    if normalized in TRUE_VALUES:
        return True

    if normalized in FALSE_VALUES:
        return False

    raise ValueError(f"Invalid boolean value for {name}")


def _read_positive_int(value: str, name: str) -> int:
    """Parse a positive integer environment value, or raise.

    Zero and negative values are rejected: a rate limit of 0 or a body cap
    of 0 would silently block every request instead of protecting anything.
    """
    try:
        number = int(value.strip())
    except (TypeError, ValueError):
        raise ValueError(f"Invalid integer value for {name}") from None

    if number <= 0:
        raise ValueError(f"{name} must be greater than zero")

    return number



def _read_unit_float(value: str, name: str) -> float:
    """Parse a float in (0, 1], or raise."""
    try:
        number = float(value.strip())
    except (TypeError, ValueError):
        raise ValueError(f"Invalid float value for {name}") from None
    if not math.isfinite(number) or number <= 0 or number > 1:
        raise ValueError(f"{name} must be in the range (0, 1]")
    return number

def on_vercel() -> bool:
    """Vercel sets VERCEL=1 and its disk is read-only apart from /tmp."""
    return bool(os.environ.get("VERCEL"))


def writable(path: str) -> str:
    """Send a relative data file to /tmp when the working directory is read-only."""
    if not on_vercel():
        return path
    if path.startswith("/") or path.startswith("\\"):
        return path
    return os.path.join("/tmp", os.path.basename(path))


def load_settings(
    environ: Mapping[str, str] | None = None,
) -> Settings:
    """Build Settings from an environment mapping.

    ``environ`` is read directly when given (used by tests, and it takes
    precedence over anything else). Otherwise a local ``.env`` file is
    loaded with ``override=False``, so real environment variables always
    win over the file.
    """
    source: Mapping[str, str]

    if environ is None:
        dotenv_path = Path(".env")
        if dotenv_path.is_file():
            # override=False: a real environment variable always wins
            # over the same key in the file.
            load_dotenv(dotenv_path, override=False)
        source = os.environ
    else:
        source = environ

    provider = source.get("AI_PROVIDER", DEFAULT_PROVIDER).strip().lower()
    if not provider:
        provider = DEFAULT_PROVIDER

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
        vision_enabled=_read_bool(
            source.get("VISION_ENABLED", "false"),
            "VISION_ENABLED",
        ),
        voice_max_bytes=_read_positive_int(
            source.get("VOICE_MAX_BYTES", str(DEFAULT_VOICE_MAX_BYTES)),
            "VOICE_MAX_BYTES",
        ),
        voice_max_seconds=_read_positive_int(
            source.get("VOICE_MAX_SECONDS", str(DEFAULT_VOICE_MAX_SECONDS)),
            "VOICE_MAX_SECONDS",
        ),
        vision_model=source.get("VISION_MODEL", "").strip(),
        context_budget_chars=_read_positive_int(
            source.get("CONTEXT_BUDGET_CHARS", "2000"), "CONTEXT_BUDGET_CHARS"
        ),
        vision_max_bytes=_read_positive_int(
            source.get("VISION_MAX_BYTES", str(DEFAULT_VISION_MAX_BYTES)),
            "VISION_MAX_BYTES",
        ),
        vision_max_sequence_frames=_read_positive_int(
            source.get(
                "VISION_MAX_SEQUENCE_FRAMES",
                str(DEFAULT_VISION_MAX_SEQUENCE_FRAMES),
            ),
            "VISION_MAX_SEQUENCE_FRAMES",
        ),
        rate_limit_requests=_read_positive_int(
            source.get("RATE_LIMIT_REQUESTS", str(DEFAULT_RATE_LIMIT_REQUESTS)),
            "RATE_LIMIT_REQUESTS",
        ),
        rate_limit_window_seconds=_read_positive_int(
            source.get(
                "RATE_LIMIT_WINDOW_SECONDS",
                str(DEFAULT_RATE_LIMIT_WINDOW_SECONDS),
            ),
            "RATE_LIMIT_WINDOW_SECONDS",
        ),
        max_request_bytes=_read_positive_int(
            source.get("MAX_REQUEST_BYTES", str(DEFAULT_MAX_REQUEST_BYTES)),
            "MAX_REQUEST_BYTES",
        ),
        ai_timeout_seconds=_read_positive_int(
            source.get("AI_TIMEOUT_SECONDS", str(DEFAULT_AI_TIMEOUT_SECONDS)),
            "AI_TIMEOUT_SECONDS",
        ),
        ai_max_attempts=_read_positive_int(
            source.get("AI_MAX_ATTEMPTS", str(DEFAULT_AI_MAX_ATTEMPTS)),
            "AI_MAX_ATTEMPTS",
        ),
        ai_base_url=source.get("AI_BASE_URL", DEFAULT_AI_BASE_URL),
        chain_rpc_url=source.get("CHAIN_RPC_URL", DEFAULT_CHAIN_RPC_URL),
        memory_db_path=source.get("MEMORY_DB_PATH", DEFAULT_MEMORY_DB_PATH),
        knowledge_path=writable(source.get("KNOWLEDGE_PATH", "knowledge.json")),
        wallet_read_url=source.get("WALLET_READ_URL", ""),
        wallet_address=source.get("WALLET_ADDRESS", ""),
        wallet_net=source.get("WALLET_NET", "shardeum"),
        reasoning_plan_enabled=_read_bool(
            source.get("REASONING_PLAN_ENABLED", "true"), "REASONING_PLAN_ENABLED"
        ),
        ecosystem_seed=_read_bool(
            source.get("ECOSYSTEM_SEED", "true"), "ECOSYSTEM_SEED"
        ),
        auth_required=_read_bool(
            source.get("AUTH_REQUIRED", "false"), "AUTH_REQUIRED"
        ),
        auth_password_hash=source.get("AUTH_PASSWORD_HASH", ""),
        auth_session_secret=source.get("AUTH_SESSION_SECRET", ""),
        memory_encryption_key=source.get("MEMORY_ENCRYPTION_KEY", ""),
        memory_semantic_enabled=_read_bool(
            source.get("MEMORY_SEMANTIC_ENABLED", "false"),
            "MEMORY_SEMANTIC_ENABLED",
        ),
        memory_embedding_model_path=source.get(
            "MEMORY_EMBEDDING_MODEL_PATH", ""
        ),
        memory_daily_max=_read_positive_int(
            source.get("MEMORY_DAILY_MAX", "50"), "MEMORY_DAILY_MAX"
        ),
        memory_semantic_mode=(
            source.get("MEMORY_SEMANTIC_MODE", "hybrid").strip().lower()
            if source.get("MEMORY_SEMANTIC_MODE", "hybrid").strip().lower()
            in ("hybrid", "semantic", "lexical")
            else "hybrid"
        ),
        memory_semantic_threshold=_read_unit_float(
            source.get(
                "MEMORY_SEMANTIC_THRESHOLD",
                str(DEFAULT_MEMORY_SEMANTIC_THRESHOLD),
            ),
            "MEMORY_SEMANTIC_THRESHOLD",
        ),
        client_api_key=source.get("CLIENT_API_KEY", ""),
    )
