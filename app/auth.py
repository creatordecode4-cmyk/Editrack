"""Password login with a signed cookie. The signing key changes on every restart."""

import hashlib
import hmac
import secrets
import time

from fastapi import HTTPException, Request

COOKIE = "session"
MAX_AGE = 12 * 3600
_KEY = secrets.token_bytes(32)
_fails: list[float] = []


def _sign(expires: str) -> str:
    return hmac.new(_KEY, expires.encode(), hashlib.sha256).hexdigest()


def new_cookie() -> str:
    expires = str(int(time.time()) + MAX_AGE)
    return f"{expires}.{_sign(expires)}"


def valid(cookie: str | None) -> bool:
    expires, _, sig = (cookie or "").partition(".")
    return (
        expires.isascii()
        and expires.isdigit()
        and hmac.compare_digest(sig.encode(), _sign(expires).encode())
        and int(expires) > time.time()
    )


def check_password(given: str, expected: str) -> bool:
    """Compare in constant time, and allow at most 10 wrong tries in 5 minutes."""
    now = time.time()
    _fails[:] = [t for t in _fails if now - t < 300]
    if len(_fails) >= 10:
        raise HTTPException(429, "Bahut baar galat password. 5 minute baad try karo.")
    ok = bool(expected) and hmac.compare_digest(given.encode(), expected.encode())
    if not ok:
        _fails.append(now)
    return ok


def require_login(request: Request):
    if not valid(request.cookies.get(COOKIE)):
        raise HTTPException(401, "Pehle login karo.")
