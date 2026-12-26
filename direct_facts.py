"""Answer a clear Tazvera question with the checked fact itself.

No model is asked, so an address or a date cannot be changed on the way. A
Tazvera question with no checked fact gets an honest "I do not know".
"""

import re
import unicodedata


def plain(text: str) -> str:
    """Lower case, no nukta, and one spelling of the name."""
    text = unicodedata.normalize("NFD", (text or "").lower()).replace("\u093c", "")
    return re.sub("ताजवेरा|ताझवेरा|तजवेरा|तझवेरा", "tazvera", text).strip()


ASK = ("क्या", "काय", "म्हणजे", "what", "बद्दल", "बारे")
HOW_MAKE = ("कैसे बना", "कसे बनव", "कसा बनव", "कसं बनव", "how to create", "how do i create", "how do i make")
HOW_SEND = ("कैसे भेज", "कसे पाठव", "कसा पाठव", "how to send", "how do i send")
WHEN = ("कब", "कधी", "when", "तारीख", "date")
BUY = ("खरीद", "खरेदी", "विकत", "presale", "प्रीसेल", "सेल", "buy", "sale")
CHAIN = ("चेन", "chain")
WALLET = ("वॉलेट", "wallet")

# name: (groups of words that must all be present, titles by language)
RULES = {
    "what_tzv": ((("tzv",), ASK + ("पता", "पत्ता", "address", "सप्लाई", "supply", "कुल", "एकूण")),
                 {"hi": "official: TZV क्या है", "mr": "official: TZV म्हणजे काय", "en": "official: What is TZV"}),
    "buy_tzv": ((("tzv",), BUY),
                {"hi": "official: TZV कहाँ खरीदें, सेल या presale", "mr": "official: TZV कुठे खरेदी", "en": "official: Where to buy TZV"}),
    "locks": ((("tzv", "tazvera"), ("लॉक", "lock"), WHEN),
              {"hi": "official: TZV लॉक कब खुलेंगे", "mr": "official: TZV लॉक कधी उघडणार", "en": "official: When TZV locks open"}),
    "what_wallet": ((WALLET, ("tazvera",), ASK),
                    {"hi": "wallet: Tazvera वॉलेट क्या है", "mr": "wallet: Tazvera वॉलेट म्हणजे काय", "en": "wallet: What is Tazvera wallet"}),
    "make_wallet": ((WALLET, HOW_MAKE),
                    {"hi": "wallet: नया वॉलेट कैसे बनाएँ", "mr": "wallet: नवीन वॉलेट कसे बनवायचे", "en": "wallet: How to create a wallet"}),
    "send": ((("पैस", "कॉइन", "money", "coin"), HOW_SEND),
             {"hi": "wallet: पैसा कैसे भेजें और पाएँ", "mr": "wallet: पैसे कसे पाठवायचे", "en": "wallet: How to send money"}),
    "what_chain": ((CHAIN, ("tazvera",), ASK + ("किस पर", "कशावर")),
                   {"hi": "network: Tazvera चेन क्या है", "mr": "network: Tazvera चेन म्हणजे काय", "en": "network: What is Tazvera chain"}),
    "chain_when": ((CHAIN, WHEN, ("चालू", "लॉन्च", "शुरू", "सुरू", "launch", "live", "start")),
                   {"hi": "unfinished: Tazvera चेन कब चालू होगी", "mr": "unfinished: Tazvera चेन कधी सुरू होणार", "en": "unfinished: When will the chain launch"}),
    "chain_fee": ((CHAIN, ("फीस", "शुल्क", "fee"), ("कितनी", "किती", "how much")),
                  {"hi": "fees: चेन की फ़ीस कितनी है", "mr": "fees: चेनची फी"}),
}
MAX_LENGTH = 90
NOT_SIMPLE = re.compile("क्यों|का बर|गलती|चूक|चोरी|खो गया|हरवल|नहीं हो|नहीं हु|पर नहीं|झाले नाही|why")
MARATHI = re.compile("काय|म्हणजे|कसे|कसा|कसं|कधी|आहे|कुठे|किती|मला|बद्दल")
QUESTION = re.compile("क्या|कहाँ|कहां|कैसे|कब|किस|कितन|कौन|काय|कसे|कसा|कधी|कुठे|किती|कोण|म्हणजे|बद्दल|बारे|what|how|when|where|who|\\?")

GREETINGS = {
    "hi": "नमस्ते भाऊ! बताइए, मैं क्या मदद करूँ?",
    "mr": "नमस्कार भाऊ! सांगा, काय मदत करू?",
    "en": "Hello! How can I help you?",
}
UNKNOWN = {
    "hi": "इसकी पक्की जानकारी मेरे पास नहीं है, इसलिए मैं अंदाज़ा नहीं लगाऊँगा। tazvera.com देखिए या contact@tazvera.com पर पूछिए।",
    "mr": "याची खात्रीशीर माहिती माझ्याकडे नाही, म्हणून मी अंदाज लावणार नाही. tazvera.com पहा किंवा contact@tazvera.com वर विचारा.",
    "en": "I do not have checked information on this, so I will not guess. See tazvera.com or ask contact@tazvera.com.",
}


def spoken(message: str, chosen: str) -> str:
    """Marathi words in the message win over the chosen language."""
    return "mr" if MARATHI.search(message or "") else chosen


def greeting(message: str, chosen: str) -> tuple[str, str] | None:
    word = plain(message).strip(" !.?।")
    if word not in ("hi", "hello", "hey", "हाय", "हॅलो", "हेलो"):
        return None
    language = chosen if chosen in GREETINGS else "hi"
    return GREETINGS[language], language


WHO = {
    "hi": "मैं Tazvera AI साथी हूँ। मुझे Tazvera वॉलेट और चेन के बारे में मदद के लिए बनाया गया है। यह प्रोजेक्ट दत्तू सोनवणे का है।",
    "mr": "मी Tazvera AI साथी आहे. Tazvera वॉलेट आणि चेनबद्दल मदतीसाठी मला बनवले आहे. हा प्रोजेक्ट दत्तू सोनवणे यांचा आहे.",
    "en": "I am the Tazvera AI Companion, built to help with the Tazvera wallet and chain. This is Dattu Sonawane's project.",
}
WHO_ASKED = re.compile(
    "who (made|created|built) you|who are you|तुम कौन|आप कौन|तुम्हें किसने|आपको किसने|"
    "तू कोण|तुम्ही कोण|तुला कोणी|तुम्हाला कोणी"
)


def who(message: str, chosen: str) -> tuple[str, str] | None:
    """A fixed answer about the companion itself."""
    text = plain(message)
    if len(text) > 60 or not WHO_ASKED.search(text):
        return None
    if MARATHI.search(text) or "कोण" in text:
        language = "mr"
    elif re.search("[a-z]", text) and not re.search("[\u0900-\u097f]", text):
        language = "en"
    else:
        language = "hi"
    return WHO[language], language


def find(message: str, entries, language: str = "hi"):
    """The one fact this question clearly asks for, or None."""
    text = plain(message)
    if not text or len(text) > MAX_LENGTH or NOT_SIMPLE.search(text):
        return None
    hits = [
        titles
        for groups, titles in RULES.values()
        if all(any(plain(word) in text for word in group) for group in groups)
    ]
    if len(hits) != 1:
        return None
    title = hits[0].get(spoken(message, language))
    return next((e for e in entries if e.title == title), None)


def unknown(message: str, language: str) -> str | None:
    """An honest answer for a Tazvera question that has no checked fact."""
    text = plain(message)
    about = "tzv" in text or "tazvera" in text
    if not about or not (QUESTION.search(text) or text in ("tzv", "tazvera")):
        return None
    return UNKNOWN.get(spoken(message, language), UNKNOWN["en"])
