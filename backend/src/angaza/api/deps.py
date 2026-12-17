"""Auth dependencies: bearer resolution for staff/guest + RBAC guard.

PERMISSIONS.md §3.1 audience rules implemented here:
  * staff access token (aud=staff) -> User + effective permissions (RBAC);
  * guest identity token (aud=customer) -> GuestIdentity + guest permission
    set (D-6: identical to customer; store-scoped by construction);
  * refresh cookie exists only on /auth endpoints (path-scoped, HttpOnly).
No endpoint accepts a token from a URL/query string (API_SPECIFICATION §7).
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Cookie, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import Settings, get_settings
from ..core.errors import AuthRequiredError, PermissionDeniedError
from ..core.tenant import TenantContext
from ..db.engine import get_sessionmaker
from ..db.models import GuestIdentity, User
from ..db.repository import GuestRepository
from ..modules.identity.tokens import TokenService
from ..modules.rbac.service import GUEST_PERMISSIONS, RBACService

# Cookie name (IDENTITY_DESIGN §4): HttpOnly; Secure; SameSite=Strict;
# Path=/api/v1/auth — never a bearer surface for API calls.
REFRESH_COOKIE = "angaza_refresh"


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """One session per request; rollback on error (session_scope pattern)."""
    maker = get_sessionmaker()
    async with maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


def get_settings_dep() -> Settings:
    return get_settings()


def get_token_service(
    settings: Annotated[Settings, Depends(get_settings_dep)],
) -> TokenService:
    return TokenService(settings)


@dataclass(frozen=True, slots=True)
class StaffPrincipal:
    user: User
    permissions: frozenset[str]


@dataclass(frozen=True, slots=True)
class GuestPrincipal:
    identity: GuestIdentity
    store_id: uuid.UUID
    permissions: frozenset[str]


def _bearer_token(request: Request) -> str:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise AuthRequiredError()
    token = header[7:].strip()
    if not token:
        raise AuthRequiredError()
    return token


async def staff_principal(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
) -> StaffPrincipal:
    """Resolve a staff access token -> user + effective permissions."""
    claims = tokens.verify(_bearer_token(request), expected_aud="staff")
    user = await db.get(User, uuid.UUID(claims.sub))
    if user is None or user.deleted_at is not None:
        raise AuthRequiredError("Invalid token.")
    rbac = RBACService(db)
    perms = await rbac.effective_permissions(user)
    request.state.tenant_user_id = str(user.id)
    return StaffPrincipal(user=user, permissions=perms)


async def guest_principal(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
) -> GuestPrincipal:
    """Resolve a guest identity token -> identity + store scope (D-6)."""
    claims = tokens.verify(_bearer_token(request), expected_aud="customer")
    if claims.gid is None or claims.store is None:
        raise AuthRequiredError("Missing store scope.")
    ctx = TenantContext(store_id=claims.store)
    repo = GuestRepository(db, ctx)
    identity = await repo.get(uuid.UUID(claims.gid))
    # Rolling TTL (IDENTITY_DESIGN §2): activity extends identity expiry.
    now = datetime.now(UTC)
    identity.last_seen_at = now
    identity.expires_at = now + timedelta(minutes=tokens.settings.guest_token_ttl_minutes)
    await db.commit()
    request.state.tenant_store_id = claims.store
    return GuestPrincipal(
        identity=identity,
        store_id=uuid.UUID(claims.store),
        permissions=GUEST_PERMISSIONS,
    )


def require_permission(
    permission: str,
) -> Callable[..., Awaitable[StaffPrincipal]]:
    """RBAC guard factory (FR-RBAC-01): 403 when lacking, same-tenant."""

    async def _guard(
        principal: Annotated[StaffPrincipal, Depends(staff_principal)],
    ) -> StaffPrincipal:
        if permission not in principal.permissions:
            raise PermissionDeniedError(permission)
        return principal

    return _guard


def refresh_cookie(raw: str | None = Cookie(default=None, alias=REFRESH_COOKIE)) -> str | None:
    return raw
