"""Secret scrubbing for anything that might reach a log or an operator.

Two layers, because provider libraries leak in two different ways: they echo
the credential you configured (a literal string) and they echo tokens they
found in headers or payloads (a recognisable shape).
"""

import re
from collections.abc import Iterable

REDACTED = "***REDACTED***"

# Secrets shorter than this are not scrubbed: replacing a two-character string
# everywhere would corrupt the message without protecting anything.
MIN_SECRET_LENGTH = 4

SECRET_PATTERNS = (
    # A 32-byte hex private key, and a PEM block: both are secrets a person can
    # paste by accident while asking for help with a wallet.
    re.compile(r"\b0x[0-9a-fA-F]{64}\b"),
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"AIzaSy[0-9A-Za-z_-]{10,}"),
    re.compile(r"sk-[0-9A-Za-z]{16,}"),
    re.compile(r"ghp_[0-9A-Za-z]{16,}"),
    re.compile(r"Bearer\s+[0-9A-Za-z._-]+", re.IGNORECASE),
)


# Contact details are not secrets, but they do not belong in a stored
# conversation either. A card or PAN is left as a shape, never as digits.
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
    """Replace known secrets and anything shaped like a token."""
    scrubbed = str(text or "")

    # Replace longer credentials first. Otherwise a shorter configured
    # secret can consume the prefix of a longer one and leave its suffix visible.
    candidates = sorted(
        (secret for secret in secrets if isinstance(secret, str) and len(secret) >= MIN_SECRET_LENGTH),
        key=len,
        reverse=True,
    )
    for secret in candidates:
        scrubbed = scrubbed.replace(secret, REDACTED)

    for pattern in SECRET_PATTERNS:
        scrubbed = pattern.sub(REDACTED, scrubbed)

    return scrubbed
