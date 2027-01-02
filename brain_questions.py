"""The yardstick for the brain: questions whose right answer is decided in advance.

Each topic: a word the right answer must contain (Hindi, English), then the ways
people ask. Written by the project, not collected from real users.
"""

# (hindi_marker, english_marker, [hindi askings], [english askings], [hinglish askings])
TOPICS = [
    ("8118", "8118", ["TZV क्या है?", "TZV के बारे में बताओ", "TZV टोकन का पता क्या है?", "TZV की सप्लाई कितनी है?"], ["What is TZV?", "Tell me about TZV", "What is the TZV contract address?", "What is the TZV supply?"], ["tzv kya hai", "tzv ke bare me batao"]),
    ("presale", "sale", ["TZV कहाँ खरीदें?", "TZV कैसे खरीदूँ?", "TZV की presale कब है?"], ["Where can I buy TZV?", "How to buy TZV?", "Is there a TZV sale?"], ["tzv kaha se kharide"]),
    ("2027", "2027", ["TZV के लॉक कब खुलेंगे?", "TZV लॉक की तारीख क्या है?"], ["When do TZV locks open?", "TZV lock date?"], ["tzv lock kab khulega"]),
    ("सेल्फ़", "self-custody", ["Tazvera वॉलेट क्या है?", "ताजवेरा वॉलेट के बारे में बताओ"], ["What is Tazvera wallet?", "Tell me about the Tazvera wallet"], ["tazvera wallet kya hai"]),
    ("12", "12", ["नया वॉलेट कैसे बनाएँ?", "वॉलेट कैसे बनाते हैं?", "मुझे वॉलेट बनाना है, कैसे करूँ?"], ["How do I create a wallet?", "How to make a new wallet?", "I want to create a wallet, how?"], ["wallet kaise banaye"]),
    ("PIN", "PIN", ["पैसे कैसे भेजें?", "कॉइन कैसे भेजूँ?", "किसी को पैसे भेजने का तरीका क्या है?"], ["How do I send coins?", "How to send money?", "How can I send crypto to a friend?"], ["paise kaise bheje"]),
    ("Receive", "Receive", ["पैसे कैसे पाएँ?", "मेरा पता कहाँ मिलेगा?"], ["How to receive money?", "Where is my address?"], ["paise kaise mangaye"]),
    ("Backup", "backup", ["बैकअप कैसे लें?", "वॉलेट का बैकअप कहाँ है?"], ["How do I backup my wallet?", "Where is backup?"], ["backup kaise le"]),
    ("Language", "Language", ["भाषा कैसे बदलें?"], ["How do I change the language?", "Where to change language?"], ["bhasha kaise badle"]),
    ("Settings", "Settings", ["नेटवर्क कैसे बदलें?", "थीम कहाँ बदलें?"], ["How do I change network?", "Where to change the theme?"], ["network kaise badle"]),
    ("दत्तू", "Dattu", ["Tazvera किसने बनाया?", "Tazvera का मालिक कौन है?"], ["Who made Tazvera?", "Who is the founder of Tazvera?"], ["tazvera kisne banaya"]),
    ("contact@tazvera.com", "contact@tazvera.com", ["Tazvera से संपर्क कैसे करें?"], ["How to contact support?"], ["support se contact kaise kare"]),
    ("12", "12", ["वॉलेट का PIN भूल गया", "मैं वॉलेट का पिन भूल गई हूँ"], ["I forgot my wallet PIN", "Forgot the PIN of my wallet"], ["wallet ka pin bhul gaya"]),
    ("बैकअप", "backup", ["मेरे 12 शब्द खो गए", "12 शब्द गुम हो गए"], ["I lost my 12 words", "Lost my seed phrase"], ["mere 12 shabd kho gaye"]),
    ("ठग", "scam", ["कोई मेरे 12 शब्द माँग रहा है", "किसी ने 12 शब्द मांगे हैं"], ["Someone is asking for my 12 words", "A man asked for my seed phrase"], ["koi mere 12 shabd mang raha hai"]),
    ("ऑडिट", "audit", ["क्या Tazvera का ऑडिट हुआ है?"], ["Is Tazvera audited?"], ["tazvera audit hua hai kya"]),
    ("prototype", "prototype", ["Tazvera चेन क्या है?", "ताजवेरा चेन के बारे में बताओ"], ["What is Tazvera chain?", "Tell me about Tazvera chain"], ["tazvera chain kya hai"]),
    ("तारीख", "date", ["Tazvera चेन कब चालू होगी?"], ["When will the Tazvera chain launch?"], ["tazvera chain kab chalu hogi"]),
    ("बही", "record", ["ब्लॉकचेन क्या है?", "ब्लॉकचेन कैसे काम करती है?", "ब्लॉकचेन समझाइए"], ["What is a blockchain?", "How does blockchain work?", "Explain blockchain"], ["blockchain kya hai"]),
    ("गैस", "gas", ["गैस फीस क्या है?", "गैस क्यों लगती है?"], ["What is gas fee?", "Why do I pay gas?"], ["gas fee kya hai"]),
    ("प्रोग्राम", "program", ["smart contract क्या है?"], ["What is a smart contract?"], ["smart contract kya hota hai"]),
    ("टोकन", "token", ["टोकन क्या होता है?"], ["What is a token?"], ["token kya hai"]),
    ("2009", "2009", ["Bitcoin क्या है?", "बिटकॉइन के बारे में बताओ"], ["What is Bitcoin?", "Tell me about BTC"], ["bitcoin kya hai"]),
    ("ETH", "ETH", ["Ethereum क्या है?"], ["What is Ethereum?"], ["ethereum kya hai"]),
    ("BNB", "BNB", ["BNB क्या है?"], ["What is BNB?"], ["bnb kya hai"]),
    ("SOL", "SOL", ["Solana क्या है?"], ["What is Solana?"], ["solana kya hai"]),
    ("POL", "POL", ["Polygon क्या है?"], ["What is Polygon?"], ["polygon kya hai"]),
    ("sharding", "sharding", ["Shardeum क्या है?"], ["What is Shardeum?"], ["shardeum kya hai"]),
    ("चाबी", "key", ["क्रिप्टो वॉलेट क्या होता है?", "वॉलेट कैसे काम करता है?"], ["What is a crypto wallet?", "How does a wallet work?"], ["crypto wallet kya hota hai"]),
    ("शब्द", "words", ["seed phrase क्या है?"], ["What is a seed phrase?"], ["seed phrase kya hai"]),
    ("DEX", "DEX", ["DEX क्या है?", "DEX कैसे काम करता है?"], ["What is a DEX?", "How does a DEX work?"], ["dex kya hai"]),
    ("कंपनी", "company", ["Exchange क्या है?"], ["What is an exchange?"], ["exchange kya hota hai"]),
    ("RWA", "real world", ["RWA क्या है?"], ["What is RWA?"], ["rwa kya hai"]),
    ("NFT", "NFT", ["NFT क्या है?"], ["What is an NFT?"], ["nft kya hai"]),
    ("Stablecoin", "stablecoin", ["Stablecoin क्या है?", "USDT क्या है?"], ["What is a stablecoin?", "What is USDT?"], ["usdt kya hai"]),
    ("staking", "staking", ["Staking क्या है?"], ["What is staking?", "What is mining?"], ["staking kya hai"]),
    ("ठगी", "scam", ["क्रिप्टो ठगी से कैसे बचें?"], ["What are common crypto scams?", "How to avoid a crypto scam?"], ["crypto scam se kaise bache"]),
    # asked by the owner in his own words
    ("PIN", "PIN", ["Tazvera Wallet kaise काम करता है", "Tazvera वॉलेट कैसे काम करता है?"], ["How does Tazvera wallet work?"], []),
    ("ऑडिट", "audit", ["Tazvera wallet safe है क्या", "क्या Tazvera वॉलेट सुरक्षित है?"], ["Is Tazvera wallet safe?"], []),
    ("Review", "Review", ["Token Swap कैसे करे", "swap कैसे करें?"], ["How do I swap tokens?"], ["swap kaise kare"]),
    ("गैस", "gas", ["Swap नहीं चल रहा", "मेरा swap फेल हो गया"], ["My swap is not working", "swap failed"], []),
]


def questions() -> list[tuple[str, str, str]]:
    """(question, language, marker) for every asking."""
    out = []
    for hindi_mark, english_mark, hindi, english, mixed in TOPICS:
        out += [(q, "hi", hindi_mark) for q in hindi]
        out += [(q, "en", english_mark) for q in english]
        out += [(q, "hi", hindi_mark) for q in mixed]
    return out
