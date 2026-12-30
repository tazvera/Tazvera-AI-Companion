"""Secret scrubbing for anything that might reach a log or an operator.

Two layers, because provider libraries leak in two different ways: they echo
the credential you configured (a literal string) and they echo tokens they
found in headers or payloads (a recognisable shape).
"""

import re
from collections.abc import Iterable

REDACTED = "***REDACTED***"
MIN_SECRET_LENGTH = 4

SECRET_PATTERNS = (
    # Wallet secrets and private-key files.
    re.compile(r"\b0x[0-9a-fA-F]{64}\b"),
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
    # Google Gemini, OpenAI and Anthropic provider credentials.
    re.compile(r"AIzaSy[0-9A-Za-z_-]{10,}"),
    re.compile(r"sk-ant-[0-9A-Za-z_-]{20,}"),
    re.compile(r"sk-proj-[0-9A-Za-z_-]{20,}"),
    re.compile(r"sk-[0-9A-Za-z]{16,}"),
    # GitHub classic and fine-grained access tokens.
    re.compile(r"gh[pousr]_[0-9A-Za-z]{16,}"),
    re.compile(r"github_pat_[0-9A-Za-z_]{20,}"),
    # Slack bot, user, app and refresh tokens.
    re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}", re.IGNORECASE),
    # Common cloud and package-registry credentials.
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"glpat-[0-9A-Za-z_-]{20,}"),
    re.compile(r"npm_[0-9A-Za-z]{20,}"),
    # A compact signed JWT; all three segments must be present.
    re.compile(r"\beyJ[0-9A-Za-z_-]{5,}\.[0-9A-Za-z_-]{5,}\.[0-9A-Za-z_-]{5,}\b"),
    # Credentials passed in an HTTP Authorization header.
    re.compile(r"Bearer\s+[0-9A-Za-z._-]+", re.IGNORECASE),
)

PII_PATTERNS = (
    (re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[CARD]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL]"),
    (re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"), "[PHONE]"),
)


def redact_pii(text: str) -> str:
    """Blank out contact details and long numbers, keeping the sentence."""
    scrubbed = str(text or "")
    for pattern, replacement in PII_PATTERNS:
        scrubbed = pattern.sub(replacement, scrubbed)
    return scrubbed


def redact_secrets(text: str, secrets: Iterable[str] = ()) -> str:
    """Replace known secrets and common provider/platform token shapes.

    Literal configured credentials are replaced first, then recognisable
    token formats are scrubbed. The function is intentionally idempotent:
    applying it to already-scrubbed text does not reveal or change a secret.
    """
    scrubbed = str(text or "")
    for secret in secrets:
        if secret and len(secret) >= MIN_SECRET_LENGTH:
            scrubbed = scrubbed.replace(secret, REDACTED)
    for pattern in SECRET_PATTERNS:
        scrubbed = pattern.sub(REDACTED, scrubbed)
    return scrubbed
