"""Staff invitation token helpers (Stage 1B)."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

INVITATION_TTL_HOURS = 72


def generate_token() -> tuple[str, bytes]:
    """Return (raw_token, sha256_hash). Raw token is shown once, hash stored."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


def hash_token(raw: str) -> bytes:
    return hashlib.sha256(raw.encode("utf-8")).digest()


def default_expiry() -> datetime:
    return datetime.now(UTC) + timedelta(hours=INVITATION_TTL_HOURS)
