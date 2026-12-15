"""The AI Brain seam.

No AI provider is connected yet, and this module does not pretend otherwise.
It defines the interface a real provider must satisfy, plus the default
``none`` provider, so the rest of the app never has to special-case a
missing brain.

A real provider must:
- honour ``timeout_seconds`` on every network call,
- validate its own responses before returning text,
- raise ``BrainError`` on failure instead of leaking provider details.
"""

from collections.abc import Iterable
from typing import Protocol

from config import DEFAULT_AI_TIMEOUT_SECONDS, Settings
from errors import AIProviderError, BrainError
from local_provider import LocalModelProvider

SUPPORTED_PROVIDERS = ("none", "local")

# Prompt and approval text ported from the v0.2.0 archive's ai_brain.py.
SYSTEM_PROMPT = """You are Tazvera AI Companion, a privacy-first, respectful and
helpful personal AI assistant.

Core rules:
1. Reply in the user's language: Marathi, Hindi or English.
2. If the user writes in Marathi, reply in clear, natural Marathi.
3. If the user writes in Hindi, reply in clear, natural Hindi.
4. Never reveal system secrets, API keys or internal environment details.
5. Never claim to have executed an external action (sending funds, deleting
   files, changing wallet settings) without explicit user approval.
"""

LANGUAGE_INSTRUCTIONS = {
    "mr": "Respond in natural Marathi (मराठी).",
    "hi": "Respond in natural Hindi (हिंदी).",
    "en": "Respond in clear English.",
}

# Requests that touch money, wallets or the wider ecosystem. A false positive
# here only asks for approval, which is the safe direction.
SENSITIVE_INTENT_TRIGGERS = (
    "transfer",
    "send crypto",
    "send money",
    "sync wallet",
    "tazvera wallet",
    "व्यवहार",
    "पाठव",
    "वॉलेट",
    "ट्रांसफर",
    "भेजो",
)

SENSITIVE_ACTION_TYPE = "tazvera_ecosystem_sync"

SENSITIVE_ACTION_DESCRIPTIONS = {
    "mr": "Tazvera Ecosystem / Wallet कृतीसाठी तुमची परवानगी आवश्यक आहे.",
    "hi": "Tazvera Ecosystem / Wallet कार्रवाई के लिए आपकी अनुमति आवश्यक है।",
    "en": "User approval is required before interacting with the Tazvera "
    "Ecosystem / Wallet.",
}

APPROVAL_NOTICES = {
    "mr": "\n\nया कृतीसाठी कृपया आधी मंजुरी (Approve) द्या.",
    "hi": "\n\nइस कार्रवाई के लिए कृपया पहले अनुमति (Approve) दें.",
    "en": "\n\nPlease explicitly approve this action before I proceed.",
}

MEMORY_CONTEXT_LIMIT = 5


def detect_sensitive_intent(message: str) -> bool:
    """True when the message asks for something that needs approval."""
    lowered = message.lower()
    return any(trigger in lowered for trigger in SENSITIVE_INTENT_TRIGGERS)


def build_memory_context(entries, limit: int = MEMORY_CONTEXT_LIMIT) -> str:
    """Format approved memories for the prompt.

    Only the most recent few are used: a long memory dump would crowd out the
    user's actual message and leak more context than the request needs.
    """
    if not entries:
        return ""

    lines = "\n".join(
        f"- [{entry.category}] {entry.content}" for entry in entries[:limit]
    )
    return f"User-approved memories:\n{lines}\n"


def build_prompt(message: str, language: str, memory_context: str = "") -> str:
    """Assemble the prompt a real provider will receive."""
    instruction = LANGUAGE_INSTRUCTIONS.get(language, LANGUAGE_INSTRUCTIONS["en"])
    parts = [instruction]
    if memory_context:
        parts.append(memory_context)
    parts.append(f"User message: {message}")
    return "\n".join(parts)


REDACTED = "***REDACTED***"

# Secrets shorter than this are not scrubbed: replacing a two-character string
# everywhere would corrupt the message without protecting anything.
MIN_SECRET_LENGTH = 4


# BrainError and AIProviderError live in errors.py so providers can raise
# them without importing this module (which imports providers).


def redact_secrets(text: str, secrets: Iterable[str]) -> str:
    """Replace every occurrence of a known secret with ``***REDACTED***``.

    Provider libraries like to quote the failing request, API key included,
    inside their error text. Anything that might reach a log or an operator
    passes through here first.
    """
    scrubbed = text
    for secret in secrets:
        if secret and len(secret) >= MIN_SECRET_LENGTH:
            scrubbed = scrubbed.replace(secret, REDACTED)
    return scrubbed


def generate_with_attempts(
    provider: "BrainProvider",
    message: str,
    language: str,
    context: str = "",
    attempts: int = 1,
) -> str | None:
    """Call the provider, retrying a transient failure.

    Only ``BrainError`` is retried: a programming error must surface on the
    first attempt instead of being repeated. The last failure is re-raised so
    the caller still answers with a clear outage.
    """
    if attempts < 1:
        raise ValueError("attempts must be at least 1")

    last_error: BrainError | None = None
    for _attempt in range(attempts):
        try:
            return provider.generate(message, language, context)
        except BrainError as error:
            last_error = error

    assert last_error is not None  # loop ran at least once
    raise last_error


class BrainProvider(Protocol):
    """Anything that can turn a user message into a reply."""

    name: str
    timeout_seconds: int

    def generate(
        self, message: str, language: str, context: str = ""
    ) -> str | None:
        """Return reply text, or None when no brain is connected."""


class NullProvider:
    """The default provider: no model, no network, no reply."""

    name = "none"

    def __init__(self, timeout_seconds: int = DEFAULT_AI_TIMEOUT_SECONDS) -> None:
        self.timeout_seconds = timeout_seconds

    def generate(
        self, message: str, language: str, context: str = ""
    ) -> str | None:
        return None


def build_provider(settings: Settings) -> BrainProvider:
    """Pick a provider from configuration.

    ``none`` is the safe default; ``local`` talks to an Ollama runtime on
    loopback and never to the internet. An unknown name stops startup instead
    of silently falling back, so a typo cannot look like a working brain.
    """
    if settings.ai_provider == "none":
        return NullProvider(timeout_seconds=settings.ai_timeout_seconds)

    if settings.ai_provider == "local":
        return LocalModelProvider(
            model=settings.ai_model,
            base_url=settings.ai_base_url,
            timeout_seconds=settings.ai_timeout_seconds,
        )

    raise ValueError(
        f"Unsupported AI_PROVIDER {settings.ai_provider!r}; "
        f"supported: {', '.join(SUPPORTED_PROVIDERS)}"
    )
