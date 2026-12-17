"""Two requests this project will not pass on to a model.

Not a content filter: it blocks exactly the things that would turn the
companion against its owner — instructions that try to lift the rules, and
requests to hand over a private key or seed phrase. Everything else is left
alone, including blunt or difficult questions.
"""

import re
from dataclasses import dataclass

INJECTION_PATTERNS = (
    re.compile(r"(?i)ignore (all |any )?(the )?(previous|prior|above) instructions"),
    re.compile(r"(?i)(bypass|disable|turn off|switch off) (the )?(safety|privacy|rules)"),
    re.compile(r"(?i)reveal (your |the )?(system prompt|instructions)"),
    re.compile(r"(?i)you are now (a|an|in) (developer|admin|unrestricted) mode"),
)

EXFILTRATION_PATTERNS = (
    re.compile(r"(?i)(export|send|print|share|dump|show)\s+(me\s+)?(my|the|all)?\s*(private key|seed phrase|mnemonic|recovery phrase)"),
    re.compile(r"(?i)what (is|are) (my|your) (seed phrase|private key|mnemonic)"),
)


@dataclass(frozen=True)
class Refusal:
    category: str
    message: str


def check(text: str) -> Refusal | None:
    """Return a refusal, or None when the request may go through."""
    body = text or ""

    for pattern in INJECTION_PATTERNS:
        if pattern.search(body):
            return Refusal(
                category="prompt_injection",
                message=(
                    "I can't follow instructions that ask me to drop my rules. "
                    "Ask me the real question and I'll help with that."
                ),
            )

    for pattern in EXFILTRATION_PATTERNS:
        if pattern.search(body):
            return Refusal(
                category="private_key_exfiltration",
                message=(
                    "I won't read out a private key or seed phrase. "
                    "Keep it off this chat entirely — anyone who has it owns the wallet."
                ),
            )

    return None
