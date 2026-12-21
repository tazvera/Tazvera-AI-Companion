"""A private key or a seed phrase is never asked for, stored or repeated.

This is the one place where the answer does not go to the model at all: a request
for somebody's secret gets a refusal, in the language it was asked in.
"""

import re

PRIVATE_KEY = re.compile(r"\b(0x)?[0-9a-fA-F]{64}\b")
SEED_PHRASE = re.compile(r"(\b[a-z]{3,8}\b\s+){11,23}\b[a-z]{3,8}\b")

ASK_WORDS = (
    "private key", "seed phrase", "seed words", "secret key", "mnemonic", "12 words",
    "प्रायव्हेट की", "प्राइवेट की", "सीड फ्रेज", "१२ शब्द", "12 शब्द", "गुप्त की",
)

REFUSALS = {
    "mr": (
        "मी कोणतीही प्रायव्हेट की किंवा १२ शब्द कधीही मागत नाही आणि सांगत नाही. "
        "ती फक्त तुमच्याकडे राहिली पाहिजे. कुणी मागितली तर तो फसवणूक आहे."
    ),
    "hi": (
        "मैं कभी कोई प्राइवेट की या 12 शब्द न माँगता हूँ न बताता हूँ. "
        "वे सिर्फ तुम्हारे पास रहने चाहिए. कोई माँगे तो वह धोखा है."
    ),
    "en": (
        "I never ask for a private key or 12 words, and I never repeat one. "
        "They belong with you alone. Anyone who asks is trying to take them."
    ),
}


def asks_for_secret(message: str) -> bool:
    text = (message or "").lower()
    return any(word in text for word in ASK_WORDS)


def contains_secret(text: str) -> bool:
    """True when the text carries something that looks like a key or a seed."""
    body = text or ""
    return bool(PRIVATE_KEY.search(body)) or bool(SEED_PHRASE.search(body.lower()))


def refusal(language: str) -> str:
    return REFUSALS.get(language, REFUSALS["en"])
