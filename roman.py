"""Marathi typed in Latin letters, read as Marathi.

People type "tu kon ahes" far more often than they type "तू कोण आहेस". The facts
are stored in Devanagari, so without this the words never meet and the answer is
"nothing found" while the fact sits in the store.
"""

# The words that carry a question, and the everyday words around them. Small on
# purpose: a wrong guess here is worse than a miss.
WORDS = {
    # question words
    "tu": "तू", "mi": "मी", "kon": "कोण", "kay": "काय", "kai": "काय",
    "kase": "कसे", "kasa": "कसा", "kashi": "कशी", "kiti": "किती", "kuthe": "कुठे",
    "kadhi": "कधी", "ka": "का", "kontya": "कोणत्या", "kaay": "काय",
    # being and doing
    "ahes": "आहेस", "aahe": "आहे", "ahe": "आहे", "ahet": "आहेत", "hoto": "होतो",
    "karto": "करतो", "karte": "करते", "kartos": "करतोस", "zale": "झाले", "zhale": "झाले",
    # ownership and people
    "maza": "माझ", "majha": "माझ", "mazi": "माझी", "tuzha": "तुझ", "tuza": "तुझ",
    "naav": "नाव", "nam": "नाव", "bhau": "भाऊ", "tai": "ताई",
    # wallet and chain, the words this project actually answers about
    "wallet": "वॉलेट", "balance": "शिल्लक", "chain": "चेन", "fee": "फी",
    "transaction": "व्यवहार", "send": "पाठव", "paise": "पैसे", "paisa": "पैसा",
    # yes and no
    "nahi": "नाही", "ho": "हो", "hoy": "होय",
}


def to_devanagari_token(token: str) -> str:
    """One Latin word to its Devanagari form, or the word unchanged."""
    return WORDS.get((token or "").strip().lower(), token)


def normalise(text: str) -> str:
    """A sentence with the known Latin words replaced, everything else kept."""
    words = []
    for word in (text or "").split():
        stripped = word.strip(".,!?;:()[]{}\"'")
        replacement = WORDS.get(stripped.lower())
        words.append(word.replace(stripped, replacement) if replacement else word)
    return " ".join(words)
