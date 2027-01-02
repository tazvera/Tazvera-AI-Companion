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


ASK = ("क्या", "काय", "म्हणजे", "what", "बद्दल", "बारे", "tell me about")
HOW_MAKE = ("कैसे बना", "बनाना है", "make a new wallet", "to create a wallet", "कसे बनव", "कसा बनव", "कसं बनव", "how to create", "how do i create", "how do i make")
HOW_SEND = ("कैसे भेज", "भेजने का", "कसे पाठव", "कसा पाठव", "how to send", "how do i send")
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
# People in trouble: checked before the "too complicated" filter below.
HELP = {
    "lost_pin": ((("pin", "पिन"), ("भूल", "विसर", "forgot"), WALLET + ("tazvera",)),
                 {"hi": "security: वॉलेट का PIN भूल गए", "mr": "security: वॉलेटचा PIN विसरलात", "en": "security: Forgot wallet PIN"}),
    "lost_words": ((("12 शब्द", "12 words", "seed phrase"), ("खो ", "खो गए", "गुम", "भूल", "हरव", "विसर", "lost", "forgot")),
                   {"hi": "security: वॉलेट के 12 शब्द खो गए", "mr": "security: वॉलेटचे 12 शब्द हरवले", "en": "security: Lost the 12 words"}),
}
# Answers for people in trouble. Kept here, not in the knowledge base, so they
# never colour a model's answer to an unrelated question.
# Source: tazvera-wallet api/ai.js, "KEYS & SAFETY" (read 2026-12-26).
HELP_TEXT = {
    "security: वॉलेट का PIN भूल गए": "PIN भूल जाएँ तो वह वापस नहीं मिलता। 12 शब्दों से (या बैकअप फ़ाइल और उसके पासवर्ड से) वॉलेट दोबारा लाकर नया PIN लगाइए। 12 शब्द किसी को मत बताइए।",
    "security: वॉलेटचा PIN विसरलात": "विसरलेला PIN परत मिळत नाही. 12 शब्दांनी (किंवा बॅकअप फाईल आणि तिच्या पासवर्डने) वॉलेट पुन्हा आणून नवीन PIN लावा. 12 शब्द कोणालाही सांगू नका.",
    "security: Forgot wallet PIN": "A forgotten PIN cannot be recovered. Restore the wallet with your 12 words (or the backup file and its password) and set a new PIN. Never share the words.",
    "security: वॉलेट के 12 शब्द खो गए": "12 शब्द हम या कोई भी वापस नहीं ला सकता। अगर वॉलेट अभी आपके फ़ोन पर खुलता है, तो तुरंत Settings में Backup and restore से बैकअप फ़ाइल बनाइए। फ़ोन और शब्द दोनों खो जाएँ और बैकअप न हो, तो पैसा वापस नहीं मिलेगा।",
    "security: वॉलेटचे 12 शब्द हरवले": "12 शब्द कोणीही परत आणू शकत नाही. वॉलेट अजून फोनवर उघडत असेल तर लगेच Settings मधील Backup and restore मधून बॅकअप फाईल बनवा. फोन आणि शब्द दोन्ही गेले आणि बॅकअप नसेल तर पैसे परत मिळणार नाहीत.",
    "security: Lost the 12 words": "Nobody can bring back your 12 words. If the wallet still opens on your phone, make a backup file now under Settings, Backup and restore. If both phone and words are lost with no backup, the money cannot be recovered.",
}


class Checked:
    """A checked answer shaped like a knowledge entry."""

    def __init__(self, title: str) -> None:
        self.id = "help"
        self.title = title
        self.body = HELP_TEXT[title]
        self.source = "tazvera/tazvera-wallet api/ai.js"
        self.checked_at = "2026-12-26"


HELP_TEXT.update({
    "extra: tzt": "TZT Shardeum Testnet का मुफ़्त टेस्ट टोकन है। इसकी कोई असली कीमत नहीं।",
    "extra: tzt en": "TZT is a free test token on Shardeum Testnet. It has no real value.",
    "extra: price": "दाम का अनुमान या खरीदने-बेचने की सलाह मैं नहीं देता। अपनी जाँच खुद कीजिए।",
    "extra: price en": "I do not predict prices or advise you to buy or sell. Please check for yourself.",
    "extra: words asked": "अपने 12 शब्द किसी को मत दीजिए। जो माँगे वह ठग है। Tazvera टीम कभी नहीं माँगती।",
    "extra: words asked en": "Never give your 12 words to anyone. Whoever asks is a scammer. The Tazvera team never asks.",
    "extra: founder": "Tazvera के संस्थापक दत्तू सोनवणे हैं। X और Telegram: @TazveraApp",
    "extra: founder en": "Tazvera was founded by Dattu Sonawane. X and Telegram: @TazveraApp",
    "extra: audit": "कोड और contracts की अपने-आप होने वाली जाँच होती है। यह किसी पेशेवर संस्था का ऑडिट नहीं है।",
    "extra: audit en": "The code and contracts have automated checks. This is not an audit by a professional firm.",
})


def _both(key: str) -> dict:
    return {"hi": f"extra: {key}", "mr": f"extra: {key}", "en": f"extra: {key} en"}


HELP.update({
    "tzt": ((("tzt",), ("क्या", "what")), _both("tzt")),
    "price": ((("tzv",), ("price", "दाम", "भाव", "कीमत", "should i buy", "खरीदना चाहिए")), _both("price")),
    "words_asked": ((("12 शब्द", "12 words", "seed phrase"), ("माँग", "मांग", "asking", "asked", "asks")), _both("words asked")),
    "founder": ((("tazvera",), ("किसने बनाया", "who made", "who founded", "founder", "संस्थापक", "मालिक कौन")), _both("founder")),
    "audit": ((("tazvera",), ("ऑडिट", "audit")), _both("audit")),
})
# Swap text follows tazvera-wallet app/swap (read 2027-01-02).
HELP_TEXT.update({
    "extra: works": "Tazvera वॉलेट में आपकी चाबी आपके फ़ोन पर PIN से बंद रहती है और कॉइन ब्लॉकचेन पर दर्ज रहते हैं। आप भेज, पा और माँग सकते हैं; हर भेजने से पहले पुष्टि और PIN लगता है। ऐप: app.tazvera.com",
    "extra: works en": "In Tazvera wallet your key stays on your phone behind a PIN, and your coins are recorded on the blockchain. You can send, receive and request; every send needs a confirm and your PIN. App: app.tazvera.com",
    "extra: safe": "चाबी सिर्फ़ आपके फ़ोन पर रहती है, भेजने पर PIN लगता है और Shield संदिग्ध पते पर चेतावनी देता है। पर कोई वॉलेट पूरी तरह जोखिम-मुक्त नहीं: पेशेवर ऑडिट नहीं हुआ है। 12 शब्द किसी को न दें।",
    "extra: safe en": "Your key stays on your phone, sending needs your PIN, and Shield warns about risky addresses. No wallet is free of risk: there has been no professional audit. Never share your 12 words.",
    "extra: swap": "dApps स्क्रीन पर Swap खोलिए। नेटवर्क BNB Smart Chain या Ethereum रखिए, दोनों टोकन और रकम चुनिए, मिलने वाली कम से कम रकम देखकर Review दबाइए, फिर PIN से Approve और Swap कीजिए। यह असली पैसा है।",
    "extra: swap en": "Open Swap on the dApps screen. Use BNB Smart Chain or Ethereum, pick both tokens and the amount, check the minimum received, press Review, then Approve and Swap with your PIN. This is real money.",
    "extra: swap fail": "ये जाँचिए: (1) नेटवर्क BNB Smart Chain या Ethereum हो, (2) गैस के लिए BNB या ETH बचा हो, (3) रकम बैलेंस से ज़्यादा न हो, (4) भाव तेज़ी से बदल रहा हो तो थोड़ी देर बाद कोशिश करें। फिर भी न हो तो स्क्रीन की गलती वाली लिखावट contact@tazvera.com पर भेजें। 12 शब्द कभी न भेजें।",
    "extra: swap fail en": "Check: (1) the network is BNB Smart Chain or Ethereum, (2) you have BNB or ETH left for gas, (3) the amount is not more than your balance, (4) if the price is moving fast, try a little later. If it still fails, send the error text to contact@tazvera.com. Never send your 12 words.",
})
_FAIL = ("नहीं चल", "नहीं हो", "फेल", "फ़ेल", "अटक", "not working", "failed", "fails", "stuck", "nahi chal", "nahi ho")
HELP.update({
    "swap_fail": ((("swap", "स्वैप"), _FAIL), _both("swap fail")),
    "swap": ((("swap", "स्वैप"), ("कैसे", "how", "kaise")), _both("swap")),
    "works": ((WALLET, ("tazvera",), ("काम करता", "काम करती", "how does", "work")), _both("works")),
    "safe": ((WALLET, ("tazvera",), ("safe", "सुरक्षित", "सेफ")), _both("safe")),
})
MAX_LENGTH = 90
NOT_SIMPLE = re.compile("क्यों|का बर|गलती|चूक|चोरी|खो गया|हरवल|नहीं हो|नहीं हु|पर नहीं|झाले नाही|why")
MARATHI = re.compile("विसर|हरव|वॉलेटच|काय|म्हणजे|कसे|कसा|कसं|कधी|आहे|कुठे|किती|मला|बद्दल")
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


def _matching(rules: dict, text: str) -> list:
    return [
        titles
        for groups, titles in rules.values()
        if all(any(plain(word) in text for word in group) for group in groups)
    ]


def find(message: str, entries, language: str = "hi"):
    """The one fact this question clearly asks for, or None."""
    text = plain(message)
    if not text or len(text) > MAX_LENGTH:
        return None
    rules = HELP if _matching(HELP, text) else RULES
    if rules is RULES and NOT_SIMPLE.search(text):
        return None
    hits = _matching(rules, text)
    # "TZV lock date क्या है" asks about the locks, not about what TZV is.
    if len(hits) > 1 and rules is RULES and RULES["locks"][1] in hits:
        hits = [titles for titles in hits if titles is not RULES["what_tzv"][1]]
    if len(hits) != 1:
        return None
    title = hits[0].get(spoken(message, language))
    if title in HELP_TEXT:
        return Checked(title)
    return next((e for e in entries if e.title == title), None)


def unknown(message: str, language: str) -> str | None:
    """An honest answer for a Tazvera question that has no checked fact."""
    text = plain(message)
    about = "tzv" in text or "tazvera" in text
    if not about or not (QUESTION.search(text) or text in ("tzv", "tazvera")):
        return None
    return UNKNOWN.get(spoken(message, language), UNKNOWN["en"])
