"""How to do things in the Tazvera wallet, in English and Hindi.

Taken from the wallet's own help guide (tazvera-wallet api/ai.js, read
2026-12-29). Only what that guide says: nothing is invented.
"""

import re
import unicodedata

# (words that name the job, English, Hindi)
JOBS = (
    (("send", "भेज"), "Home > Send. Enter the address and amount, check the confirm screen and give your PIN. Tazvera Shield warns about look-alike, burn and contract addresses. On Mainnet this is real money.",
     "Home > Send दबाइए। पता और रकम डालिए, पुष्टि वाली स्क्रीन जाँचकर PIN दीजिए। Tazvera Shield मिलते-जुलते, burn और contract वाले पते पर चेतावनी देता है। Mainnet पर यह असली पैसा है।"),
    (("receive", "my address", "पाऊँ", "पाएं", "पाएँ", "मंगाऊँ", "मेरा पता"), "Home > Receive shows your QR code and address. Share either one with the sender.",
     "Home > Receive पर आपका QR कोड और पता दिखता है। भेजने वाले को इनमें से कोई एक दीजिए।"),
    (("request", "माँग", "मांग"), "Home > Request makes a QR code for a fixed amount.",
     "Home > Request से तय रकम वाला QR कोड बनता है।"),
    (("scan", "स्कैन"), "Scan is at the top of the Home screen.", "Scan बटन Home स्क्रीन में सबसे ऊपर है।"),
    (("activity", "history", "transaction", "लेन-देन", "लेनदेन"), "Home > Activity shows your past transactions.",
     "Home > Activity में आपके पुराने लेन-देन दिखते हैं।"),
    (("backup", "बैकअप"), "Write your 12 words on paper. You can also make an encrypted backup file in Settings > Backup and restore, with its own password. Keep both private.",
     "12 शब्द कागज़ पर लिखिए। Settings > Backup and restore से पासवर्ड वाली बैकअप फ़ाइल भी बना सकते हैं। दोनों को निजी रखिए।"),
    (("fingerprint", "pin", "strong lock", "पिन", "फिंगरप्रिंट"), "PIN and fingerprint are in Settings. Strong lock there uses a long password instead of the PIN.",
     "PIN और fingerprint Settings में हैं। वहीं Strong lock से PIN की जगह लंबा पासवर्ड लगा सकते हैं।"),
    (("language", "भाषा"), "Change it in Settings > Language. The app has English and Hindi.",
     "Settings > Language में बदलिए। ऐप में अंग्रेज़ी और हिंदी हैं।"),
    (("currency", "rupee", "dollar", "रुपये", "रुपए", "डॉलर"), "Settings > Currency switches the balance between rupees and US dollars.",
     "Settings > Currency से बैलेंस रुपये या अमेरिकी डॉलर में दिखता है।"),
    (("network", "testnet", "mainnet", "नेटवर्क"), "The network is chosen in Settings. Testnet coins are free and have no value; Shardeum Mainnet uses real money.",
     "नेटवर्क Settings में चुनते हैं। Testnet के कॉइन मुफ़्त और बेकीमत होते हैं; Shardeum Mainnet पर असली पैसा है।"),
    (("theme", "थीम"), "Change the theme in Settings.", "थीम Settings में बदलिए।"),
    (("another wallet", "add wallet", "second wallet", "नया खाता", "दूसरा वॉलेट", "और वॉलेट"), "Tap the wallet name on Home to add more wallets.",
     "Home पर वॉलेट के नाम पर टैप करके और वॉलेट जोड़िए।"),
    (("price alarm", "alarm", "अलार्म"), "Explore > price alarm.", "Explore में price alarm है।"),
    (("converter", "convert", "कन्वर्टर"), "Explore > converter.", "Explore में converter है।"),
    (("address book", "एड्रेस बुक"), "Explore > address book keeps the addresses you use.", "Explore में address book है, जहाँ पते सहेज सकते हैं।"),
    (("bill split", "split", "बिल बाँट", "बिल बांट"), "Explore > bill split.", "Explore में bill split है।"),
    (("chart", "चार्ट"), "In Explore, tap a coin in market prices to see its chart for 24 hours, 7 days or 30 days.",
     "Explore की market prices में कॉइन पर टैप कीजिए; 24 घंटे, 7 दिन या 30 दिन का chart दिखेगा।"),
    (("quiz", "help center", "क्विज़"), "Learn has the help center and a 10-question Crypto Quiz.", "Learn में help center और 10 सवालों का Crypto Quiz है।"),
    (("tzt", "faucet", "test token"), "TZT is a free test token on Shardeum Testnet with no value. You can get it in the app.",
     "TZT Shardeum Testnet का मुफ़्त टेस्ट टोकन है, जिसकी कोई कीमत नहीं। यह ऐप में मिलता है।"),
    (("contact", "support", "संपर्क", "सपोर्ट"), "Write to contact@tazvera.com. X: @TazveraApp, Telegram: t.me/TazveraApp. Tazvera never messages you first.",
     "contact@tazvera.com पर लिखिए। X: @TazveraApp, Telegram: t.me/TazveraApp। Tazvera खुद पहले संदेश नहीं भेजता।"),
)
ASK = re.compile(r"\b(how|where|change|find)\b|कैसे|कहाँ|कहां|किधर")
# Trouble, reasons, prices and other chains are not answered from this list.
NOT_HERE = re.compile(r"\b(why|failed|stuck|lost|forgot|price of|bitcoin|ethereum|solana|metamask)\b|क्यों|गलत|नहीं|भूल|खो |अटक|काय|कसे|कसा")


def _plain(text: str) -> str:
    return " ".join(unicodedata.normalize("NFD", (text or "").lower()).replace("\u093c", "").split())


def answer(message: str) -> tuple[str, str] | None:
    """(reply, language) for one clear how-to question about the wallet."""
    text = _plain(message)
    if not text or len(text) > 90 or not ASK.search(text) or NOT_HERE.search(text):
        return None
    hits = []
    for words, english, hindi in JOBS:
        for word in map(_plain, words):
            latin = word.isascii()
            if re.search(rf"\b{re.escape(word)}\b" if latin else re.escape(word), text):
                hits.append((english, hindi))
                break
    if len(hits) != 1:
        return None
    devanagari = bool(re.search("[\u0900-\u097f]", text))
    return hits[0][1 if devanagari else 0], "hi" if devanagari else "en"
