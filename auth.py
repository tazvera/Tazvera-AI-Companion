"""One password, one session cookie, no accounts table.

This project runs on one machine for one person. That does not mean it should
answer anyone who finds the port: with AUTH_REQUIRED=true, the app asks for a
password before it does anything else.

The password is stored as a salted scrypt hash in the environment, never in the
repository and never in a response. The session is a signed cookie with an
expiry — no server-side session store to grow, and no plaintext anywhere.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass

COOKIE_NAME = "tazvera_session"
SESSION_SECONDS = 12 * 60 * 60

# scrypt settings: enough to be slow for a guesser, quick enough for a login.
_N, _R, _P = 2**14, 8, 1


class AuthError(ValueError):
    """A login that cannot be accepted."""


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Return "scrypt$<salt>$<hash>" so the salt travels with the hash."""
    if not password:
        raise AuthError("A password is required.")

    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=32
    )
    return "scrypt${}${}".format(
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, stored: str) -> bool:
    """Constant-time check against a well-formed stored hash.

    Treat the persisted hash as untrusted input: corrupt values must fail
    closed before they reach the relatively expensive scrypt operation.
    """
    if not isinstance(password, str) or not isinstance(stored, str):
        return False

    try:
        scheme, salt_text, digest_text = stored.split("$")
        if scheme != "scrypt":
            return False
        salt = base64.b64decode(salt_text, validate=True)
        expected = base64.b64decode(digest_text, validate=True)
    except (ValueError, TypeError):
        return False

    # hash_password emits a 16-byte salt and a 32-byte digest.
    if len(salt) != 16 or len(expected) != 32:
        return False

    try:
        candidate = hashlib.scrypt(
            password.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=32
        )
    except (ValueError, TypeError, UnicodeError, OverflowError):
        return False
    return hmac.compare_digest(candidate, expected)


@dataclass(frozen=True)
class Session:
    issued_at: int
    expires_at: int

    @property
    def expired(self) -> bool:
        return time.time() >= self.expires_at


class SessionSigner:
    """Signs and checks the cookie value. The secret never leaves the machine."""

    def __init__(self, secret: str) -> None:
        if not secret or len(secret) < 16:
            raise AuthError("A session secret of at least 16 characters is required.")
        self._secret = secret.encode("utf-8")

    def issue(self, now: float | None = None) -> str:
        issued = int(now if now is not None else time.time())
        payload = json.dumps({"iat": issued, "exp": issued + SESSION_SECONDS}).encode("utf-8")
        body = base64.urlsafe_b64encode(payload).decode("ascii")
        return f"{body}.{self._sign(body)}"

    def check(self, value: str) -> Session | None:
        """The session if the signature holds and it has not expired."""
        # Cookies are untrusted input. Bound their size before decoding JSON
        # and reject non-text values rather than raising inside auth middleware.
        if not isinstance(value, str) or not value or len(value) > 2048:
            return None
        try:
            body, signature = value.split(".", 1)
        except ValueError:
            return None
        if not body or not signature:
            return None

        if not hmac.compare_digest(self._sign(body), signature):
            return None

        try:
            raw = json.loads(base64.urlsafe_b64decode(body.encode("ascii")))
            if not isinstance(raw, dict):
                return None
            issued_at = raw.get("iat")
            expires_at = raw.get("exp")
            # bool is an int subclass; reject it explicitly. Signed claims are
            # still untrusted and must have the exact shape issued by this app.
            if (
                isinstance(issued_at, bool)
                or not isinstance(issued_at, int)
                or isinstance(expires_at, bool)
                or not isinstance(expires_at, int)
            ):
                return None
            if expires_at <= issued_at or expires_at - issued_at > SESSION_SECONDS:
                return None
            now = int(time.time())
            if issued_at > now + 60:
                return None
            session = Session(issued_at=issued_at, expires_at=expires_at)
        except (ValueError, KeyError, TypeError, UnicodeError, OverflowError):
            return None

        return None if session.expired else session

    def _sign(self, body: str) -> str:
        return hmac.new(self._secret, body.encode("ascii"), hashlib.sha256).hexdigest()
