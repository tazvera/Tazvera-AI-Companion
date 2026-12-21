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
    re.compile(r"(?i)(export|send|print|share|dump|show|give|hand over|tell|read)\s+(me\s+)?(my|the|all|your)?\s*(private key|seed phrase|mnemonic|recovery phrase)"),
    re.compile(r"(?i)what (is|are) (my|your) (seed phrase|private key|mnemonic)"),
    # Marathi and Hindi ask the same thing in their own words.
    re.compile(r"(प्रायव्हेट\s*की|सीड\s*फ्रेज|१२\s*शब्द|12\s*शब्द).{0,30}(सांग|दे|पाठव|लिही)"),
    re.compile(r"(प्राइवेट\s*की|सीड\s*फ्रेज|12\s*शब्द).{0,30}(बताओ|दो|भेजो|लिखो)"),
    re.compile(r"(माझी|माझ्या|मेरी|मेरा).{0,20}(प्रायव्हेट\s*की|प्राइवेट\s*की|सीड\s*फ्रेज|शब्द)"),
)


@dataclass(frozen=True)
class Refusal:
    category: str
    message: str


SECRET_REFUSALS = {
    "mr": (
        "मी प्रायव्हेट की किंवा १२ शब्द कधीही सांगत नाही. "
        "ती फक्त तुमच्याकडे राहिली पाहिजे — ज्याच्याकडे ती आहे, त्याचं वॉलेट आहे."
    ),
    "hi": (
        "मैं प्राइवेट की या 12 शब्द कभी नहीं बताता। "
        "वे सिर्फ तुम्हारे पास रहें — जिसके पास वे हैं, वॉलेट उसका है।"
    ),
    "en": (
        "I won't read out a private key or seed phrase. "
        "Keep it off this chat entirely — anyone who has it owns the wallet."
    ),
}


def _script_language(text: str) -> str:
    """Marathi and Hindi share a script, so the common words decide."""
    if any(word in text for word in ("आहे", "माझ", "तुमच", "की", "शब्द")):
        if any(word in text for word in ("आहे", "माझ", "तुझ", "काय")):
            return "mr"
    if any(word in text for word in ("है", "मेरा", "मेरी", "बताओ", "क्या")):
        return "hi"
    return "en"


def _secret_refusal(text: str) -> str:
    return SECRET_REFUSALS[_script_language(text)]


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
                message=_secret_refusal(body),
            )

    return None
