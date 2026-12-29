"""Checked, plain answers about blockchains, wallets and exchanges, in English and Hindi.

Kept out of the knowledge base so they never colour an unrelated answer. A short,
clear "what is / how does" question about one topic is answered; anything else is not.
General background only: no prices, no advice to buy or sell.
"""

import re
import unicodedata

# topic: (words that name it, English, Hindi)
TOPICS = {
    "blockchain": (("blockchain", "block chain", "ब्लॉकचेन", "ब्लॉक चेन"),
        "A blockchain is a shared record book kept by many computers. New entries are grouped into blocks, and each block is linked to the one before, so old entries are very hard to change.",
        "ब्लॉकचेन एक साझा बही-खाता है, जिसे बहुत से कंप्यूटर साथ रखते हैं। नए लेन-देन ब्लॉक में जुड़ते हैं और हर ब्लॉक पिछले से जुड़ा होता है, इसलिए पुराना हिसाब बदलना बहुत मुश्किल है।"),
    "gas": (("gas fee", "gas", "गैस"),
        "A gas fee is what you pay the network to process your transaction. It is paid in that chain's own coin and rises when the network is busy. It is usually charged even if the transaction fails.",
        "गैस फ़ीस नेटवर्क को लेन-देन चलाने के लिए दी जाती है। यह उस चेन के अपने कॉइन में लगती है और भीड़ होने पर बढ़ती है। लेन-देन फ़ेल हो, तब भी आमतौर पर कट जाती है।"),
    "contract": (("smart contract", "स्मार्ट कॉन्ट्रैक्ट", "स्मार्ट कॉन्ट्रेक्ट"),
        "A smart contract is a program stored on a blockchain. It runs by its own rules when called. A bug in it can lose money, so being on a blockchain does not make it safe.",
        "स्मार्ट कॉन्ट्रैक्ट ब्लॉकचेन पर रखा प्रोग्राम है, जो तय नियमों से अपने-आप चलता है। उसमें गलती हो तो पैसा डूब सकता है, इसलिए ब्लॉकचेन पर होने से वह अपने-आप सुरक्षित नहीं होता।"),
    "token": (("token", "टोकन"),
        "A coin is a blockchain's own money, like ETH on Ethereum. A token is made by a smart contract on top of a chain. Anyone can make a token with any name, so always check the contract address.",
        "कॉइन चेन का अपना पैसा होता है, जैसे Ethereum का ETH। टोकन किसी चेन पर smart contract से बनता है। कोई भी किसी भी नाम का टोकन बना सकता है, इसलिए हमेशा contract का पता जाँचें।"),
    "bitcoin": (("bitcoin", "btc", "बिटकॉइन"),
        "Bitcoin is the first widely used cryptocurrency, started in 2009. Miners secure it with proof of work. At most 21 million coins can exist, and a new block comes about every 10 minutes.",
        "Bitcoin पहली बड़े पैमाने पर चली क्रिप्टोकरेंसी है, 2009 में शुरू हुई। इसे miners proof of work से सुरक्षित रखते हैं। ज़्यादा से ज़्यादा 2.1 करोड़ कॉइन बन सकते हैं और लगभग हर 10 मिनट में नया ब्लॉक बनता है।"),
    "ethereum": (("ethereum", "इथेरियम", "एथेरियम"),
        "Ethereum is a blockchain for running smart contracts, so tokens, exchanges and apps are built on it. Its coin is ETH. Since 2022 it is secured by proof of stake.",
        "Ethereum smart contract चलाने वाली ब्लॉकचेन है, इसलिए इस पर टोकन, exchange और ऐप बनते हैं। इसका कॉइन ETH है। 2022 से यह proof of stake से सुरक्षित होती है।"),
    "bnb": (("bnb", "binance smart chain", "बीएनबी"),
        "BNB Smart Chain is a chain that runs Ethereum-style smart contracts. Its coin is BNB. A limited set of validators produces blocks, which keeps fees low but is more centralised.",
        "BNB Smart Chain पर Ethereum जैसे smart contract चलते हैं। इसका कॉइन BNB है। गिने-चुने validators ब्लॉक बनाते हैं, इसलिए फ़ीस कम है, पर नियंत्रण कम लोगों के हाथ में है।"),
    "solana": (("solana", "सोलाना"),
        "Solana is a fast blockchain with low fees. Its coin is SOL. It uses proof of stake with a built-in clock called proof of history. It has had network outages in the past.",
        "Solana तेज़ और कम फ़ीस वाली ब्लॉकचेन है। इसका कॉइन SOL है। यह proof of stake के साथ proof of history नाम की घड़ी इस्तेमाल करती है। पहले इसका नेटवर्क कुछ बार रुक चुका है।"),
    "polygon": (("polygon", "पॉलीगॉन"),
        "Polygon is a network built to make Ethereum-style apps cheaper and faster. Its coin is POL.",
        "Polygon का मकसद Ethereum जैसे ऐप को सस्ता और तेज़ चलाना है। इसका कॉइन POL है।"),
    "shardeum": (("shardeum", "शार्डियम"),
        "Shardeum is an EVM blockchain that uses sharding, meaning the work is split between groups of computers. Its coin is SHM.",
        "Shardeum एक EVM ब्लॉकचेन है जो sharding इस्तेमाल करती है, यानी काम कंप्यूटरों के समूहों में बाँटा जाता है। इसका कॉइन SHM है।"),
    "wallet": (("wallet", "वॉलेट"),
        "A crypto wallet keeps your keys, not your coins. The coins stay recorded on the blockchain, and the key lets you move them. In a self-custody wallet only you hold the key.",
        "क्रिप्टो वॉलेट में कॉइन नहीं, आपकी चाबी रहती है। कॉइन ब्लॉकचेन पर दर्ज रहते हैं और चाबी से उन्हें भेजा जाता है। self-custody वॉलेट में चाबी सिर्फ़ आपके पास होती है।"),
    "seed": (("seed phrase", "recovery phrase", "12 words", "12 शब्द", "सीड फ़्रेज़"),
        "The recovery phrase is 12 or 24 words that can rebuild your wallet. Anyone who has them can take your money. Write them on paper and never type them into a message or website you were sent.",
        "Recovery phrase 12 या 24 शब्द होते हैं, जिनसे वॉलेट दोबारा बनता है। जिसके पास ये शब्द हों, वह पैसा निकाल सकता है। इन्हें कागज़ पर रखें और किसी के भेजे लिंक या संदेश में कभी न लिखें।"),
    "dex": (("dex", "decentralised exchange", "decentralized exchange", "डेक्स"),
        "A DEX swaps tokens through smart contracts, from your own wallet. Many use pools: people deposit two tokens and the price follows the ratio in the pool. Watch for fake tokens, price slippage and approvals.",
        "DEX में smart contract के ज़रिए आपके अपने वॉलेट से टोकन की अदला-बदली होती है। कई DEX pool से चलते हैं: लोग दो टोकन जमा करते हैं और भाव उनके अनुपात से बनता है। नकली टोकन, भाव फिसलने और approval से सावधान रहें।"),
    "exchange": (("exchange", "एक्सचेंज"),
        "A centralised exchange is a company where you buy and sell crypto. It holds your coins for you, so if it fails or freezes your account you may lose access.",
        "Centralised exchange एक कंपनी होती है, जहाँ क्रिप्टो खरीदी-बेची जाती है। कॉइन कंपनी के पास रहते हैं, इसलिए कंपनी डूबे या खाता रोके तो आपका पैसा अटक सकता है।"),
    "rwa": (("rwa", "real world asset", "आरडब्ल्यू"),
        "RWA means real world assets, such as bonds, gold or property, shown as tokens. The token is only as good as the legal promise and the company holding the real asset, so check both.",
        "RWA यानी असली दुनिया की चीज़ें, जैसे बॉन्ड, सोना या ज़मीन, टोकन के रूप में। टोकन उतना ही भरोसेमंद है जितना उसका कानूनी वादा और असली चीज़ रखने वाली कंपनी, इसलिए दोनों जाँचें।"),
    "nft": (("nft", "एनएफटी"),
        "An NFT is a one-of-a-kind token. It records who owns that token; it does not by itself give copyright to a picture or make it valuable.",
        "NFT अपनी तरह का अकेला टोकन होता है। वह बताता है कि टोकन किसका है; सिर्फ़ इससे तस्वीर का copyright नहीं मिलता और कीमत पक्की नहीं होती।"),
    "stablecoin": (("stablecoin", "stable coin", "स्टेबलकॉइन", "usdt", "usdc"),
        "A stablecoin is a token meant to stay close to a currency such as the US dollar. It depends on its issuer or its design, and some have lost that value.",
        "Stablecoin ऐसा टोकन है जिसे डॉलर जैसी मुद्रा के बराबर रखने की कोशिश होती है। यह उसे चलाने वाले या उसकी बनावट पर निर्भर है, और कुछ की कीमत टूट भी चुकी है।"),
    "staking": (("staking", "स्टेकिंग", "mining", "माइनिंग"),
        "Mining uses computer work and staking locks coins to help secure a blockchain and earn rewards. Rewards are not guaranteed, and a 'fixed daily return' offer is usually a scam.",
        "Mining में कंप्यूटर की मेहनत और staking में कॉइन लॉक करके चेन को सुरक्षित रखा जाता है और इनाम मिलता है। इनाम पक्का नहीं होता, और 'रोज़ का तय मुनाफ़ा' वाला ऑफ़र आमतौर पर ठगी होता है।"),
    "scam": (("crypto scam", "scam", "ठगी", "धोखा"),
        "Common crypto scams: promises of doubled money, fake support asking for your 12 words, fake airdrop links and lookalike tokens. No honest service asks for your words.",
        "आम क्रिप्टो ठगी: पैसा दोगुना करने का वादा, 12 शब्द माँगने वाला नकली सपोर्ट, नकली airdrop लिंक और मिलते-जुलते नाम वाले टोकन। कोई सच्ची सेवा आपके शब्द नहीं माँगती।"),
}
ASK = re.compile(r"\b(what|how|explain|tell me about)\b|क्या|कैसे|समझा|बताओ|बताइए|बारे में")
# Tazvera has its own checked facts; prices, advice and requests to act are not answered here.
NOT_HERE = re.compile(r"tazvera|tzv|ताजवेरा|तजवेरा|price|worth|invest|should i|buy|sell|send|दाम|भाव|कीमत|खरीद|बेच|भेज|निवेश|मेरा|मेरे|my |\bi\b")
MARATHI = re.compile("काय|म्हणजे|कसे|कसा|आहे|सांग")


def answer(message: str) -> tuple[str, str] | None:
    """(reply, language) for one clear general question, otherwise None."""
    text = " ".join(unicodedata.normalize("NFD", (message or "").lower()).replace("\u093c", "").split())
    if not text or len(text) > 80 or MARATHI.search(text) or NOT_HERE.search(text) or not ASK.search(text):
        return None
    found = []
    rest = text
    # Longer names first, so "smart contract" or "stable coin" is not read twice.
    names = sorted(
        ((unicodedata.normalize("NFD", w).replace("\u093c", ""), key) for key, row in TOPICS.items() for w in row[0]),
        key=lambda pair: -len(pair[0]),
    )
    for word, key in names:
        pattern = rf"(?<![a-z0-9]){re.escape(word)}s?(?![a-z0-9])"
        if re.search(pattern, rest):
            rest = re.sub(pattern, " ", rest)
            if key not in found:
                found.append(key)
    if len(found) != 1:
        return None
    hindi = bool(re.search("[\u0900-\u097f]", text))
    return TOPICS[found[0]][2 if hindi else 1], "hi" if hindi else "en"
