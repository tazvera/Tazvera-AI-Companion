"""A reply should not be half one script and half another.

"तुमची balance 12 आहे" is neither Marathi nor English: a person reads it, but it
reads like a machine. This notices it so one correction can be asked for.
"""

import re

DEVANAGARI = re.compile(r"[\u0900-\u097f]")
LATIN_WORD = re.compile(r"[A-Za-z]{3,}")

# Words that are legitimately Latin inside a Marathi sentence.
ALLOWED = {
    "tazvera", "shardeum", "shm", "tzv", "usdt", "bnb", "eth", "btc", "ollama",
    "api", "url", "http", "https", "www", "com", "app", "json", "id", "ok",
}


def latin_words(text: str) -> list[str]:
    return [
        word.lower()
        for word in LATIN_WORD.findall(text or "")
        if word.lower() not in ALLOWED
    ]


def is_mixed(text: str) -> bool:
    """True when a reply carries real words in both scripts."""
    return bool(DEVANAGARI.search(text or "")) and bool(latin_words(text))


def correction_line(language: str) -> str:
    name = {"mr": "Marathi", "hi": "Hindi", "en": "English"}.get(language, "English")
    return (
        f"[Correction] That answer mixed two scripts. Answer again in {name} only, "
        "in one script, nothing else."
    )
