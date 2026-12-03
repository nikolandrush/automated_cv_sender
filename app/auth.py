"""Small single-user authentication helpers for the private Career Assistant."""

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time


PASSWORD_SCHEME = "pbkdf2_sha256"
SESSION_TTL_SECONDS = 12 * 60 * 60


class LoginThrottle:
    """In-memory brute-force guard for the single-user login form."""

    def __init__(self, max_failures: int = 10, window_seconds: int = 300) -> None:
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> list[float]:
        attempts = [attempt for attempt in self._failures.get(key, []) if now - attempt < self.window_seconds]
        if attempts:
            self._failures[key] = attempts
        else:
            self._failures.pop(key, None)
        return attempts

    def is_blocked(self, key: str) -> bool:
        with self._lock:
            return len(self._recent(key, time.monotonic())) >= self.max_failures

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._failures.setdefault(key, []).append(time.monotonic())

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"{PASSWORD_SCHEME}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = encoded.split("$", 2)
        if scheme != PASSWORD_SCHEME:
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return hmac.compare_digest(actual, expected)


def create_session(username: str, secret: str) -> str:
    payload = {"sub": username, "exp": int(time.time()) + SESSION_TTL_SECONDS, "jti": secrets.token_urlsafe(12)}
    encoded = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).rstrip(b"=")
    signature = hmac.new(secret.encode(), encoded, hashlib.sha256).digest()
    signed = encoded + b"." + base64.urlsafe_b64encode(signature).rstrip(b"=")
    return signed.decode()


def read_session(token: str | None, secret: str) -> str | None:
    if not token or not secret or "." not in token:
        return None
    encoded_text, signature_text = token.split(".", 1)
    try:
        encoded = encoded_text.encode()
        provided = base64.urlsafe_b64decode(signature_text + "=" * (-len(signature_text) % 4))
        expected = hmac.new(secret.encode(), encoded, hashlib.sha256).digest()
        payload = json.loads(base64.urlsafe_b64decode(encoded + b"=" * (-len(encoded) % 4)))
    except (ValueError, TypeError, json.JSONDecodeError):
        return None
    if not hmac.compare_digest(provided, expected) or int(payload.get("exp", 0)) < int(time.time()):
        return None
    username = payload.get("sub")
    return username if isinstance(username, str) and username else None
