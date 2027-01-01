"""Read-only Tazvera Chain intelligence.

Ported from the v0.4.0 pack. Two guarantees are enforced here, not documented:

- Only a loopback RPC endpoint is accepted, so chain data never comes from a
  third-party node.
- Only allow-listed read methods can be called. Anything that could sign,
  broadcast or touch consensus is refused before a request is built.

The AI observes and warns. It never acts on the chain.
"""

import ipaddress
import json
from datetime import datetime, timezone
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

# A reading older than this is still shown, and marked: an old number that looks
# fresh is worse than no number.
STALE_AFTER_SECONDS = 60

DEFAULT_RPC_URL = "http://127.0.0.1:26657"

ALLOWED_READ_ONLY_METHODS = frozenset(
    {
        "status",
        "health",
        "net_info",
        "block_height",
        "validator_status",
        "chain_metrics",
    }
)

FORBIDDEN_WRITE_KEYWORDS = frozenset(
    {
        "sign",
        "send",
        "broadcast",
        "transfer",
        "private",
        "key",
        "seed",
        "mnemonic",
        "consensus",
        "vote",
        "propose",
        "stake",
        "unstake",
        "slashing",
    }
)


class ChainSecurityViolationError(ValueError):
    """Raised for a non-loopback RPC URL or a method that is not read-only."""


class ChainNodeUnavailableError(Exception):
    """Raised when the local chain node cannot be reached or answers badly."""


def validate_chain_loopback_url(rpc_url: str) -> str:
    """Return a cleaned RPC URL, or refuse anything that is not loopback."""
    raw = (rpc_url or "").strip() or DEFAULT_RPC_URL

    if "://" not in raw:
        raw = f"http://{raw}"

    parsed = urllib.parse.urlparse(raw)

    if parsed.scheme not in {"http", "https"}:
        raise ChainSecurityViolationError(
            f"Unsupported URL scheme {parsed.scheme!r}: only http or https on a "
            "loopback address is allowed."
        )

    # Credentials are not needed for a local node and can disguise the true host.
    if parsed.username is not None or parsed.password is not None:
        raise ChainSecurityViolationError("Credentials in a chain RPC URL are not permitted.")
    host = (parsed.hostname or "").strip().lower()

    if host in {"127.0.0.1", "localhost", "::1"}:
        return parsed.geturl().rstrip("/")

    try:
        if ipaddress.ip_address(host).is_loopback:
            return parsed.geturl().rstrip("/")
    except ValueError:
        pass

    raise ChainSecurityViolationError(
        f"Chain RPC host {host!r} is blocked. Only a local loopback node is "
        "permitted."
    )


def validate_read_only_method(method: str) -> str:
    """Return the method name, or refuse it if it is not strictly read-only."""
    clean = (method or "").strip().lower()

    if not clean:
        raise ChainSecurityViolationError("RPC method cannot be empty.")

    for word in FORBIDDEN_WRITE_KEYWORDS:
        if word in clean:
            raise ChainSecurityViolationError(
                f"Method {method!r} contains the restricted keyword {word!r}."
            )

    if clean not in ALLOWED_READ_ONLY_METHODS:
        raise ChainSecurityViolationError(
            f"Method {method!r} is not in the read-only allow-list."
        )

    return clean


@dataclass
class TazveraChainMonitor:
    """Read-only observer for a local Tazvera Chain node."""

    rpc_url: str = DEFAULT_RPC_URL
    timeout_seconds: float = 10.0

    def __post_init__(self) -> None:
        self.rpc_url = validate_chain_loopback_url(self.rpc_url)

        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than zero.")

    def query_read_only(self, method: str) -> dict[str, Any]:
        """Call one allow-listed read method on the local node."""
        safe_method = validate_read_only_method(method)

        request = urllib.request.Request(
            self.rpc_url,
            data=json.dumps(
                {"jsonrpc": "2.0", "id": 1, "method": safe_method, "params": {}}
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request, timeout=self.timeout_seconds
            ) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError, OSError):
            raise ChainNodeUnavailableError(
                "Local Tazvera Chain node is unreachable on loopback."
            ) from None

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            raise ChainNodeUnavailableError(
                "Local chain node returned invalid JSON."
            ) from None

        return {
            "method": safe_method,
            "read_only": True,
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "data": payload.get("result", payload),
        }


def staleness(fetched_at: str, now: datetime | None = None) -> dict[str, Any]:
    """How old a reading is, and whether that is too old to trust."""
    moment = now or datetime.now(timezone.utc)
    try:
        taken = datetime.fromisoformat(fetched_at)
    except (TypeError, ValueError):
        return {"fetched_at": fetched_at, "age_seconds": None, "stale": True,
                "note": "no readable time on this reading"}

    if taken.tzinfo is None:
        taken = taken.replace(tzinfo=timezone.utc)

    age = max(int((moment - taken).total_seconds()), 0)
    stale = age > STALE_AFTER_SECONDS
    return {
        "fetched_at": fetched_at,
        "age_seconds": age,
        "stale": stale,
        "note": (
            f"read {age} seconds ago; older than {STALE_AFTER_SECONDS} seconds, so it may have moved"
            if stale
            else f"read {age} seconds ago"
        ),
    }


def summarize_health(metrics: Mapping[str, Any]) -> dict[str, Any]:
    """Turn node metrics into alerts. It observes; it never acts."""
    peers = int(metrics.get("peer_count", 0) or 0)
    catching_up = bool(metrics.get("catching_up", False))
    validator_active = bool(metrics.get("validator_active", False))

    alerts: list[str] = []
    if peers < 2:
        alerts.append("Low peer count (< 2): check P2P connectivity.")
    if catching_up:
        alerts.append("Node is still syncing blocks (catching_up=true).")
    if not validator_active:
        alerts.append("Validator is inactive or in standby mode.")

    return {
        "healthy": not alerts,
        "peer_count": peers,
        "catching_up": catching_up,
        "validator_active": validator_active,
        "alerts": alerts,
        "autonomous_action_taken": False,
    }
