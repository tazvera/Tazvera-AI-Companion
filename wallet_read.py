"""Read-only view of the wallet: balance and recent activity, never a key.

The AI may look and may quote; it may not move anything. This module only ever
issues a GET to a URL you configure, and it refuses to run at all when that URL
is not set — a half-configured wallet must say so rather than guess.
"""

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

DEFAULT_TIMEOUT_SECONDS = 8.0


class WalletReadUnavailable(RuntimeError):
    """Raised when the read endpoint is not configured or does not answer."""


@dataclass(frozen=True)
class WalletSnapshot:
    address: str
    balance: str
    symbol: str
    source: str

    def to_dict(self) -> dict:
        return {
            "address": self.address,
            "balance": self.balance,
            "symbol": self.symbol,
            "source": self.source,
            "read_only": True,
        }


def read_balance(base_url: str, address: str, timeout: float = DEFAULT_TIMEOUT_SECONDS) -> WalletSnapshot:
    if not base_url:
        raise WalletReadUnavailable(
            "No wallet read endpoint is configured. Set WALLET_READ_URL to the "
            "wallet API that returns a balance for an address."
        )
    if not address:
        raise WalletReadUnavailable("No wallet address is configured. Set WALLET_ADDRESS.")

    query = urllib.parse.urlencode({"address": address})
    url = f"{base_url.rstrip('/')}?{query}"

    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
        raise WalletReadUnavailable(f"The wallet endpoint did not answer: {error}") from None

    if not isinstance(body, dict) or "balance" not in body:
        raise WalletReadUnavailable("The wallet endpoint did not return a balance.")

    return WalletSnapshot(
        address=address,
        balance=str(body.get("balance")),
        symbol=str(body.get("symbol", "")),
        source=base_url,
    )
