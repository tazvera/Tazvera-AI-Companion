"""Hindi typed in English letters, and a few other wordings, made matchable."""

import re

# Only a message that looks like roman Hindi has its words rewritten.
ROMAN_HINDI = re.compile(r"\b(kya|kaise|kab|kaha|kahan|kisne|hai|gaya|gaye|raha|batao|le|karu|kare)\b")
PHRASES = (
    (r"\b(kya (hai|hota hai|hoti hai)|k[ey] ba+re? m(e|ein) batao)\b", "क्या है"),
    (r"\bkaise ban(aye|aaye|ayen|ata hai|ate hain)\b", "कैसे बनाएँ"),
    (r"\bkaise bhej(e|en|u|oon)\b", "कैसे भेजें"),
    (r"\bkaise (mangaye|paaye|paye)\b", "कैसे पाएँ"),
    (r"\bkaise (badle|badlen|badlu)\b", "कैसे बदलें"),
    (r"\bkaise (le|len|lu)\b", "कैसे लें"),
    (r"\bkaise (bache|bachen)\b", "कैसे बचें"),
    (r"\bkaise kare(n)?\b", "कैसे करें"),
    (r"\bkahan? (se )?kharid(e|en|u)\b", "कहाँ खरीदें"),
    (r"\bkab khul(ega|enge)\b", "कब खुलेंगे"),
    (r"\bkab (chalu|shuru) ho(gi|ga)\b", "कब चालू होगी"),
    (r"\bkisne banaya\b", "किसने बनाया"),
    (r"\bbhul (gaya|gayi)\b", "भूल गया"),
    (r"\bkho (gaya|gaye)\b", "खो गए"),
    (r"\bma+ng (raha|rahe|rahi)\b", "माँग रहा"),
    (r"\bshabd\b", "शब्द"),
    (r"\bbhasha\b", "भाषा"),
    (r"\bsampark\b", "संपर्क"),
    (r"\bthagi\b", "ठगी"),
)


def hindi(message: str) -> str:
    text = (message or "").lower()
    if text.startswith("tell me about "):
        return "what is " + text[len("tell me about "):]
    if not ROMAN_HINDI.search(text):
        return message
    changed = text
    for pattern, word in PHRASES:
        changed = re.sub(pattern, word, changed)
    return changed if changed != text else message
