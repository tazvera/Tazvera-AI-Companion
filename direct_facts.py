"""Answer a clear Tazvera question with the checked fact itself.

No model is asked, so an address or a date cannot be changed on the way.
It is deliberately strict: when in doubt it says nothing and the model answers.
"""

import re

# (fact title, groups of words). A question matches when every group is present.
RULES = (
    ("official: What is TZV", (("tzv",), ("what is", "address", "supply"))),
    ("official: Where to buy TZV", (("tzv",), ("buy", "presale", "sale"))),
    ("official: When TZV locks open", (("tzv", "tazvera"), ("lock",), ("when", "date"))),
    ("wallet: How to create a wallet", (("wallet",), ("how do i create", "how to create", "how do i make"))),
    ("wallet: How to send money", (("money", "coin"), ("how do i send", "how to send"))),
    ("unfinished: When will the chain launch", (("chain",), ("when",), ("launch", "live", "start"))),
    ("official: TZV क्या है", (("tzv",), ("क्या है", "क्या होता", "पता", "address", "सप्लाई", "कुल"))),
    ("official: TZV कहाँ खरीदें, सेल या presale", (("tzv",), ("खरीद", "presale", "प्रीसेल", "सेल"))),
    ("official: TZV लॉक कब खुलेंगे", (("लॉक", "lock"), ("कब", "तारीख"), ("tzv", "tazvera"))),
    ("wallet: Tazvera वॉलेट क्या है", (("वॉलेट", "wallet"), ("tazvera", "ताजवेरा", "तज़वेरा"), ("क्या है",))),
    ("wallet: नया वॉलेट कैसे बनाएँ", (("वॉलेट", "wallet"), ("कैसे बना",))),
    ("wallet: पैसा कैसे भेजें और पाएँ", (("पैसा", "पैसे", "कॉइन"), ("कैसे भेज",))),
    ("network: Tazvera चेन क्या है", (("चेन", "chain"), ("tazvera", "ताजवेरा", "तज़वेरा"), ("क्या है",))),
    ("unfinished: Tazvera चेन कब चालू होगी", (("चेन", "chain"), ("कब चालू", "कब लॉन्च", "कब शुरू"))),
    ("fees: चेन की फ़ीस कितनी है", (("चेन", "chain"), ("फ़ीस", "फीस"), ("कितनी",))),
)
MAX_LENGTH = 90
# Longer or two-part questions, and reports of trouble, go to the model.
NOT_SIMPLE = re.compile(r"(\bऔर क्यों\b|क्यों|गलती|चोरी|खो गया|नहीं हो|नहीं हु|पर नहीं)")


def find(message: str, entries) -> object | None:
    """The one fact this question clearly asks for, or None."""
    text = (message or "").strip().lower()
    if not text or len(text) > MAX_LENGTH or NOT_SIMPLE.search(text):
        return None
    titles = [
        title
        for title, groups in RULES
        if all(any(word in text for word in group) for group in groups)
    ]
    if len(titles) != 1:
        return None
    return next((e for e in entries if e.title == titles[0]), None)
