"""Admin authentication for 晋宜斋联络系统"""
from __future__ import annotations
import time
import hashlib
import hmac
from app.config import ADMIN_USERNAME, ADMIN_PASSWORD, SECRET_KEY


def generate_token(username: str, password: str) -> str | None:
    """Generate a session token if credentials are valid."""
    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        payload = f"{username}:{int(time.time())}"
        signature = hmac.new(
            SECRET_KEY.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()
        return f"{payload}:{signature}"
    return None


def verify_token(token: str) -> bool:
    """Verify a session token."""
    try:
        parts = token.split(":")
        if len(parts) != 3:
            return False
        username, timestamp, signature = parts

        # Check expiry (24 hours)
        if abs(int(timestamp) - int(time.time())) > 86400:
            return False

        expected = hmac.new(
            SECRET_KEY.encode(),
            f"{username}:{timestamp}".encode(),
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(signature, expected)
    except (ValueError, IndexError):
        return False
