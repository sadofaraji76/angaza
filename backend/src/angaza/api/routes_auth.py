"""/auth endpoints (API_SPECIFICATION §3.1; PERMISSIONS §3.1).

Cookie contract (IDENTITY_DESIGN §4): HttpOnly; Secure; SameSite=Strict;
Path=/api/v1/auth; host-only (no Domain). Refresh/logout additionally
require the X-Requested-With custom header (CSRF defense in depth).
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import Settings
from ..db.models import User
from ..modules.identity.service import IdentityService
from ..modules.identity.tokens import TokenService
from .deps import (
    REFRESH_COOKIE,
    GuestPrincipal,
    StaffPrincipal,
    get_db,
    get_settings_dep,
    get_token_service,
    refresh_cookie,
)

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_PATH = "/api/v1/auth"
XHR_HEADER = "X-Requested-With"
XHR_VALUE = "angaza"


class LoginBody(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class CustomerTokenBody(BaseModel):
    """{store_slug} only — no OTP field exists by schema (D-6; T-IDN-03)."""

    model_config = {"extra": "forbid"}

    store_slug: str = Field(min_length=1, max_length=80)


def _set_refresh_cookie(response: Response, raw: str, settings: Settings) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=raw,
        max_age=settings.refresh_token_days * 24 * 3600,
        secure=True,
        httponly=True,
        samesite="strict",
        path=COOKIE_PATH,
    )


def _require_xhr(request: Request) -> None:
    if request.headers.get(XHR_HEADER) != XHR_VALUE:
        # 401 AUTH_REQUIRED via the error envelope (no 403: don't reveal
        # that the cookie was understood).
        from ..core.errors import AuthRequiredError

        raise AuthRequiredError("Missing anti-CSRF header.")


@router.post("/login")
async def login(
    body: LoginBody,
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings_dep)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
) -> dict[str, Any]:
    svc = IdentityService(db, settings, tokens)
    user, access, access_exp, refresh_raw = await svc.login(
        email=body.email,
        password=body.password,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        request_id=getattr(request.state, "request_id", None),
    )
    _set_refresh_cookie(response, refresh_raw, settings)
    return {
        "access_token": access,
        "token_type": "Bearer",
        "expires_at": access_exp.isoformat(),
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "is_platform_admin": user.is_platform_admin,
        },
    }


@router.post("/refresh")
async def refresh(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings_dep)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
    cookie: Annotated[str | None, Depends(refresh_cookie)],
) -> dict[str, Any]:
    _require_xhr(request)  # CSRF defense in depth (IDENTITY_DESIGN §4)
    if not cookie:
        from ..core.errors import AuthRequiredError

        raise AuthRequiredError("Missing refresh cookie.")
    svc = IdentityService(db, settings, tokens)
    _user, access, access_exp, new_raw = await svc.refresh(
        raw_refresh=cookie,
        ip=request.client.host if request.client else None,
        request_id=getattr(request.state, "request_id", None),
    )
    _set_refresh_cookie(response, new_raw, settings)
    return {
        "access_token": access,
        "token_type": "Bearer",
        "expires_at": access_exp.isoformat(),
    }


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings_dep)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
    cookie: Annotated[str | None, Depends(refresh_cookie)],
    principal: Annotated[StaffPrincipal | None, Depends(staff_principal_optional)],
) -> dict[str, Any]:
    _require_xhr(request)
    svc = IdentityService(db, settings, tokens)
    user_id = principal.user.id if principal else None
    await svc.logout(
        raw_refresh=cookie,
        user_id=user_id,
        request_id=getattr(request.state, "request_id", None),
        ip=request.client.host if request.client else None,
    )
    response.delete_cookie(key=REFRESH_COOKIE, path=COOKIE_PATH)
    return {"revoked": True}


@router.post("/customer-token")
async def customer_token(
    body: CustomerTokenBody,
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings_dep)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
) -> dict[str, Any]:
    """Mint a store-scoped guest identity (no OTP; D-6)."""
    svc = IdentityService(db, settings, tokens)
    guest, token, exp = await svc.mint_guest(
        store_slug=body.store_slug,
        ip=request.client.host if request.client else None,
        request_id=getattr(request.state, "request_id", None),
    )
    return {
        "guest_token": token,
        "token_type": "Bearer",
        "expires_at": exp.isoformat(),
        "guest_identity_id": str(guest.id),
        "store_id": str(guest.store_id),
    }


@router.get("/me")
async def me(
    staff: Annotated[StaffPrincipal | None, Depends(staff_principal_optional)],
    guest: Annotated[GuestPrincipal | None, Depends(guest_principal_optional)],
) -> dict[str, Any]:
    """Identity, scopes, permissions (PERMISSIONS §3.1 row /auth/me).

    Accepts staff OR customer audience; exactly one resolves.
    """
    if staff is not None:
        return {
            "audience": "staff",
            "id": str(staff.user.id),
            "email": staff.user.email,
            "full_name": staff.user.full_name,
            "is_platform_admin": staff.user.is_platform_admin,
            "permissions": sorted(staff.permissions),
        }
    if guest is not None:
        g = guest
        return {
            "audience": "customer",
            "guest_identity_id": str(g.identity.id),
            "store_id": str(g.store_id),
            "display_label": g.identity.display_label,
            "permissions": sorted(g.permissions),
        }
    from ..core.errors import AuthRequiredError

    raise AuthRequiredError()


# ---- optional principals (no 401 raise; None when the token is absent or
# of the other audience) ------------------------------------------------------


async def staff_principal_optional(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
) -> StaffPrincipal | None:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[7:].strip()
    try:
        claims = tokens.verify(token, expected_aud="staff")
    except Exception:
        return None
    user = await db.get(User, uuid.UUID(claims.sub))
    if user is None or user.deleted_at is not None:
        return None
    from ..modules.rbac.service import RBACService

    rbac = RBACService(db)
    perms = await rbac.effective_permissions(user)
    return StaffPrincipal(user=user, permissions=perms)


async def guest_principal_optional(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    tokens: Annotated[TokenService, Depends(get_token_service)],
) -> GuestPrincipal | None:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[7:].strip()
    try:
        claims = tokens.verify(token, expected_aud="customer")
    except Exception:
        return None
    if claims.gid is None or claims.store is None:
        return None
    from ..core.tenant import TenantContext
    from ..db.repository import GuestRepository

    repo = GuestRepository(db, TenantContext(store_id=claims.store))
    try:
        identity = await repo.get(uuid.UUID(claims.gid))
    except Exception:
        return None
    from ..modules.rbac.service import GUEST_PERMISSIONS
    from .deps import GuestPrincipal

    return GuestPrincipal(
        identity=identity, store_id=uuid.UUID(claims.store), permissions=GUEST_PERMISSIONS
    )
