"""Read-only view of the wallet: balance and recent activity, never a key.

The AI may look and may quote; it may not move anything. This module only ever
issues a GET to a URL you configure, and it refuses to run at all when that URL
is not set — a half-configured wallet must say so rather than guess.
"""

import json
import math
import urllib.error
import urllib.parse
import urllib.request
import time
from dataclasses import dataclass
from datetime import datetime, timezone

DEFAULT_TIMEOUT_SECONDS = 8.0
# A balance does not change every second, and a chat should not hammer
# somebody else's RPC. Fifteen seconds is short enough to feel live.
CACHE_SECONDS = 15.0
MAX_CACHE_ENTRIES = 256
_CACHE: dict[tuple[str, str, str], tuple[float, "WalletSnapshot"]] = {}


class WalletReadUnavailable(RuntimeError):
    """Raised when the read endpoint is not configured or does not answer."""


@dataclass(frozen=True)
class WalletSnapshot:
    address: str
    balance: str
    symbol: str
    source: str
    net: str = "shardeum"
    fetched_at: str = ""

    def to_dict(self) -> dict:
        return {
            "address": self.address,
            "balance": self.balance,
            "symbol": self.symbol,
            "source": self.source,
            "net": self.net,
            "fetched_at": self.fetched_at,
            "read_only": True,
        }


def read_balance(
    base_url: str,
    address: str,
    net: str = "shardeum",
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> WalletSnapshot:
    if not base_url:
        raise WalletReadUnavailable(
            "No wallet read endpoint is configured. Set WALLET_READ_URL to the "
            "wallet API that returns a balance for an address."
        )
    if not address:
        raise WalletReadUnavailable("No wallet address is configured. Set WALLET_ADDRESS.")

    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise WalletReadUnavailable("Wallet read timeout must be a positive finite number.")
    if not math.isfinite(timeout) or timeout <= 0:
        raise WalletReadUnavailable("Wallet read timeout must be a positive finite number.")

    # Expire old entries before lookup so one-off addresses cannot make this
    # process-local cache grow forever.
    now = time.monotonic()
    for cache_key, (stored_at, _snapshot) in list(_CACHE.items()):
        if now - stored_at >= CACHE_SECONDS:
            _CACHE.pop(cache_key, None)

    # The wallet endpoint takes a network and an address: /api/wallet-balance?net=…&address=…
    cached = _CACHE.get((base_url, address, net))
    if cached and (time.monotonic() - cached[0]) < CACHE_SECONDS:
        return cached[1]

    query = urllib.parse.urlencode({"net": net, "address": address})
    url = f"{base_url.rstrip('/')}?{query}"

    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
        raise WalletReadUnavailable(f"The wallet endpoint did not answer: {error}") from None

    if not isinstance(body, dict) or "balance" not in body:
        raise WalletReadUnavailable("The wallet endpoint did not return a balance.")

    snapshot = WalletSnapshot(
        address=address,
        balance=str(body.get("balance")),
        symbol=str(body.get("symbol", "")),
        source=base_url,
        net=net,
        fetched_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    if len(_CACHE) >= MAX_CACHE_ENTRIES:
        oldest = min(_CACHE, key=lambda item: _CACHE[item][0])
        _CACHE.pop(oldest, None)
    _CACHE[(base_url, address, net)] = (time.monotonic(), snapshot)
    return snapshot
