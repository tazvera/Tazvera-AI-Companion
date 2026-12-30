"""Not everything deserves a place in memory.

Remember is a checkbox, not a promise: a greeting stored today is noise retrieved
for months. This decides what is worth keeping, and says why when it is not.
"""

import unicodedata

GREETINGS = {
    "नमस्कार", "नमस्कार भाऊ", "हॅलो", "हाय", "हो", "होय", "नाही", "बरं", "ठीक",
    "ठीक आहे", "काय", "हं", "अरे", "भाऊ", "ok", "okay", "hi", "hello", "hey",
    "thanks", "thank you", "धन्यवाद", "नमस्ते", "हाँ", "ठीक है",
}

MIN_WORDS = 3


def words(text: str) -> list[str]:
    return [word for word in (text or "").split() if any(character.isalnum() for character in word)]


def worth_remembering(message: str) -> tuple[bool, str]:
    """True when the message carries something to keep, with the reason."""
    text = (message or "").strip()
    if not text:
        return False, "an empty message"

    # Strip Unicode punctuation (including the Devanagari danda) at the
    # edges so a greeting with script-native punctuation is still recognised.
    greeting = text.casefold().strip()
    while greeting and unicodedata.category(greeting[0]).startswith(("P", "S")):
        greeting = greeting[1:].lstrip()
    while greeting and unicodedata.category(greeting[-1]).startswith(("P", "S")):
        greeting = greeting[:-1].rstrip()
    if greeting in GREETINGS:
        return False, "a greeting"

    if len(words(text)) < MIN_WORDS:
        return False, "too short to be worth keeping"

    return True, "kept"


def note(stored: bool, reason: str) -> str:
    if stored:
        return "Saved to memory on this machine."
    return f"Not saved: {reason}."
