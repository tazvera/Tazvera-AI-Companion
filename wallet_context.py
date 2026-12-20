"""Put the read-only balance in front of the model when the question is about it.

Asking "what is my balance" should be answered from the wallet, not from the
model's imagination. This fetches the balance only when the question asks for it,
so an ordinary chat costs nothing.
"""

BALANCE_WORDS = (
    "balance", "bal", "how much", "funds",
    "बॅलन्स", "शिल्लक", "किती आहे", "पैसे",
    "बैलेंस", "कितना", "पैसा", "रकम",
)


def asks_about_balance(message: str) -> bool:
    text = (message or "").lower()
    return any(word in text for word in BALANCE_WORDS)


def context_line(snapshot) -> str:
    return (
        f"[Wallet] read-only: {snapshot.balance} {snapshot.symbol} "
        f"on {snapshot.net}. Nothing can be sent from here."
    )
