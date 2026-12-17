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


def redact_secrets(text: str, secrets: Iterable[str] = ()) -> str:
    """Replace known secrets and anything shaped like a token."""
    scrubbed = str(text or "")

    for secret in secrets:
        if secret and len(secret) >= MIN_SECRET_LENGTH:
            scrubbed = scrubbed.replace(secret, REDACTED)

    for pattern in SECRET_PATTERNS:
        scrubbed = pattern.sub(REDACTED, scrubbed)

    return scrubbed
