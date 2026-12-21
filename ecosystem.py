"""What the companion knows about Tazvera Chain and Tazvera Wallet, and what it does not.

The rule here is the same one the fact store already follows: an answer may only
come from a fact that carries a source. Nothing in this module invents chain
facts — a topic with no documented entries is reported as empty, and the
companion says it has no documented answer instead of guessing.

That matters more for a chain than for small talk: a wrong fee or a wrong
security instruction costs someone money.
"""

from dataclasses import dataclass

# The topics the brain is expected to cover. "official" and "unfinished" are
# separate on purpose: saying what is not built yet is part of being useful.
TOPICS = {
    "network": "what the chain is, how it runs, what a node does",
    "transactions": "how a transfer works, what a signature means, confirmation",
    "security": "keys, seed phrases, what never to share, what this project will not do",
    "fees": "what a transaction costs and why",
    "wallet": "what the wallet does, how it is used, what it will not do for you",
    "official": "what is officially true today, with a source",
    "unfinished": "what is not built yet, stated plainly",
}


class EcosystemFactError(ValueError):
    """A fact that cannot be stored because it has no source or no topic."""


@dataclass(frozen=True)
class EcosystemFact:
    topic: str
    title: str
    body: str
    source: str


def validate(fact: dict) -> EcosystemFact:
    """A fact needs a known topic, a body and a source.

    No source means no answer: an unsourced chain fact is exactly the kind of
    thing a small model will happily invent, and the person cannot check it.
    """
    topic = (fact.get("topic") or "").strip()
    title = (fact.get("title") or "").strip()
    body = (fact.get("body") or "").strip()
    source = (fact.get("source") or "").strip()

    if topic not in TOPICS:
        raise EcosystemFactError(
            f"'{topic or 'no topic'}' is not one of the topics: {', '.join(TOPICS)}."
        )
    if not title:
        raise EcosystemFactError("An ecosystem fact needs a title.")
    if not body:
        raise EcosystemFactError("An ecosystem fact needs a body.")
    if not source:
        raise EcosystemFactError(
            "An ecosystem fact needs a source. An unsourced chain fact cannot be checked."
        )

    return EcosystemFact(topic=topic, title=title[:200], body=body[:4000], source=source[:300])


# Words that mean "this is a question about that topic", in the three
# languages this project answers in. Deliberately short: a false positive only
# adds an honest note, a false negative lets the model invent.
TOPIC_WORDS = {
    "fees": ("फी", "शुल्क", "fee", "fees", "गॅस", "gas", "किती लागतं", "cost"),
    "security": (
        "seed phrase", "सीड फ्रेज", "private key", "प्रायव्हेट की", "पासवर्ड",
        "password", "सुरक्षित", "security", "scam", "फसवणूक",
    ),
    "transactions": (
        "transaction", "व्यवहार", "ट्रांझॅक्शन", "sign", "साइन", "confirm",
        "पाठव", "transfer", "भेज",
    ),
    "wallet": ("wallet", "वॉलेट", "बटुवा", "balance", "शिल्लक", "बैलेंस"),
    "network": ("network", "नेटवर्क", "node", "नोड", "chain", "चेन"),
}


def topic_of(message: str) -> str | None:
    """The topic a question is about, if it is about one at all."""
    text = (message or "").lower()
    if not text.strip():
        return None

    for topic, words in TOPIC_WORDS.items():
        if any(word.lower() in text for word in words):
            return topic
    return None


def coverage(facts) -> dict:
    """Which topics are documented, and which are still empty.

    The companion is allowed to say "I have no documented answer" only if this
    report agrees that the topic is empty.
    """
    counts = {topic: 0 for topic in TOPICS}

    for fact in facts:
        topic = getattr(fact, "topic", None) or ""
        if not topic:
            # A fact added through /knowledge has no topic field; its title is
            # written "topic: what it says", the same way the shipped ones are.
            title = (getattr(fact, "title", "") or "").split(":", 1)[0].strip().lower()
            topic = title if title in counts else ""
        if topic in counts:
            counts[topic] += 1

    documented = [topic for topic, count in counts.items() if count]
    missing = [topic for topic, count in counts.items() if not count]

    return {
        "counts": counts,
        "documented": documented,
        "missing": missing,
        "complete": not missing,
        "topics": dict(TOPICS),
    }
