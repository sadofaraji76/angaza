"""Token minting/verification (IDENTITY_DESIGN.md §3-4; ADR-008/011).

Tokens (all HMAC-SHA256 JWTs or opaque+hashed rows, exactly one path per
token type — no token is ever placed in a URL):
  * staff access token  — aud=staff, 15 min, Bearer header (memory client-side)
  * refresh token       — opaque 256-bit, SHA-256-hashed at rest, rotating
                          chain with reuse detection (ADR-011)
  * guest identity token — aud=customer, store-scoped, rolling TTL capped
                          at 24 h (IDENTITY_DESIGN §2)
  * session tickets     — P4; only the TTL config exists in M1
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt

from ...core.config import Settings
from ...core.errors import AuthRequiredError, AuthTokenExpiredError

Audience = Literal["staff", "customer"]


@dataclass(frozen=True, slots=True)
class TokenClaims:
    sub: str
    aud: str
    exp: datetime
    jti: str
    store: str | None = None  # guest tokens: exactly one store
    gid: str | None = None  # guest identity id
    org: str | None = None  # staff tokens: optional org binding
    is_platform_admin: bool = False


class TokenService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.secret = settings.jwt_secret.get_secret_value()

    # -- staff access tokens ----------------------------------------------

    def mint_staff_access(
        self,
        *,
        user_id: str,
        org_id: str | None,
        is_platform_admin: bool,
    ) -> tuple[str, datetime]:
        exp = datetime.now(UTC) + timedelta(minutes=self.settings.access_token_minutes)
        payload = {
            "sub": user_id,
            "aud": "staff",
            "exp": int(exp.timestamp()),
            "iat": int(datetime.now(UTC).timestamp()),
            "jti": secrets.token_hex(8),
            "org": org_id,
            "is_platform_admin": is_platform_admin,
        }
        return jwt.encode(payload, self.secret, algorithm="HS256"), exp

    # -- guest identity tokens --------------------------------------------

    def mint_guest_token(
        self, *, guest_identity_id: str, store_id: str, ttl_minutes: int | None = None
    ) -> tuple[str, datetime]:
        """Store-scoped guest token; rolling TTL from store settings."""
        minutes = ttl_minutes if ttl_minutes is not None else self.settings.guest_token_ttl_minutes
        exp = datetime.now(UTC) + timedelta(minutes=minutes)
        payload = {
            "sub": guest_identity_id,
            "aud": "customer",
            "exp": int(exp.timestamp()),
            "iat": int(datetime.now(UTC).timestamp()),
            "jti": secrets.token_hex(8),
            "gid": guest_identity_id,
            "store": store_id,
        }
        return jwt.encode(payload, self.secret, algorithm="HS256"), exp

    # -- verification ------------------------------------------------------

    def verify(self, token: str, expected_aud: Audience) -> TokenClaims:
        """Verify signature + audience + expiry; raise 401 variants."""
        try:
            payload = jwt.decode(
                token,
                self.secret,
                algorithms=["HS256"],
                audience=expected_aud,
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthTokenExpiredError() from exc
        except jwt.InvalidAudienceError as exc:
            raise AuthRequiredError("Wrong token audience.") from exc
        except jwt.InvalidTokenError as exc:
            raise AuthRequiredError("Invalid token.") from exc
        return TokenClaims(
            sub=payload["sub"],
            aud=payload["aud"],
            exp=datetime.fromtimestamp(payload["exp"], tz=UTC),
            jti=payload.get("jti", ""),
            store=payload.get("store"),
            gid=payload.get("gid"),
            org=payload.get("org"),
            is_platform_admin=bool(payload.get("is_platform_admin", False)),
        )

    # -- opaque refresh tokens --------------------------------------------

    @staticmethod
    def new_opaque_token() -> str:
        """256-bit urlsafe random; transmitted only in the HttpOnly cookie."""
        return secrets.token_urlsafe(32)

    @staticmethod
    def hash_token(raw: str) -> bytes:
        """SHA-256 digest stored in refresh_tokens.token_hash (never raw)."""
        return hashlib.sha256(raw.encode("utf-8")).digest()

    @staticmethod
    def matches(raw: str, token_hash: bytes) -> bool:
        return hmac.compare_digest(TokenService.hash_token(raw), token_hash)
