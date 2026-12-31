"""Hindi typed in English letters: turn the common question words into Hindi before matching."""

import re

PHRASES = (
    (r"\bkya (hai|hota hai|hoti hai)\b", "क्या है"),
    (r"\bkaise ban(aye|aaye|ayen|ata hai|ate hain)\b", "कैसे बनाएँ"),
    (r"\bkaise bhej(e|en|u|oon)\b", "कैसे भेजें"),
    (r"\bkahan? (se )?kharid(e|en|u)\b", "कहाँ खरीदें"),
    (r"\bwallet\b(?=.*कैसे)", "वॉलेट"),
)


def hindi(message: str) -> str:
    text = (message or "").lower()
    changed = text
    for pattern, word in PHRASES:
        changed = re.sub(pattern, word, changed)
    return changed if changed != text else message
