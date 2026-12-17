"""Argon2id password hashing (FR-IDN-05).

Identical error/timing for unknown-user vs wrong-password is enforced at the
login service (dummy-hash verify), not here.
"""

from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# Conservative interactive params; tunable via config later if needed.
_hasher = PasswordHasher()  # argon2id is the default algorithm

# Constant hash of the string "dummy-password" — verified when the login
# identifier does not exist so both branches cost the same time (FR-IDN-05).
_DUMMY_HASH = _hasher.hash("dummy-password")


def dummy_hash() -> str:
    return _DUMMY_HASH


def hash_password(password: str) -> str:
    if len(password) < 10:
        raise ValueError("Password must be at least 10 characters (FR-IDN-05).")
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        # Malformed/unknown hash format -> fail closed.
        return False
