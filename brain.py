"""The AI Brain seam.

No AI provider is connected yet, and this module does not pretend otherwise.
It defines the interface a real provider must satisfy, plus the default
``none`` provider, so the rest of the app never has to special-case a
missing brain.

A real provider must:
- honour ``Settings.ai_timeout_seconds`` once that exists (not implemented),
- validate its own responses before returning text,
- raise ``BrainError`` on failure instead of leaking provider details.
"""

from typing import Protocol

from config import Settings

SUPPORTED_PROVIDERS = ("none",)


class BrainError(Exception):
    """A provider failure that is safe to report as an outage.

    The message is for logs only. It is never sent to a client, so a
    provider's raw error text cannot leak through the API.
    """


class BrainProvider(Protocol):
    """Anything that can turn a user message into a reply."""

    name: str

    def generate(self, message: str, language: str) -> str | None:
        """Return reply text, or None when no brain is connected."""


class NullProvider:
    """The default provider: no model, no network, no reply."""

    name = "none"

    def generate(self, message: str, language: str) -> str | None:
        return None


def build_provider(settings: Settings) -> BrainProvider:
    """Pick a provider from configuration.

    Only ``none`` is implemented. An unknown name stops startup instead of
    silently falling back, so a typo in ``AI_PROVIDER`` cannot look like a
    working brain.
    """
    if settings.ai_provider == "none":
        return NullProvider()

    raise ValueError(
        f"Unsupported AI_PROVIDER {settings.ai_provider!r}; "
        f"supported: {', '.join(SUPPORTED_PROVIDERS)}"
    )
