"""Tenant-scoped admin endpoints (M1 v0 isolation-test surface).

These are the M1 tenant-owned endpoints required by IMPLEMENTATION_PLAN M1
item 6 ("org A staff reading org B resources → 404 + audit row, for every
tenant-scoped endpoint that exists at M1"):
  * GET /admin/orgs/{org_id}/stores    — org-scoped store list
  * GET /admin/stores/{store_id}/users — store-scoped staff list
Scope comes from the STAFF TOKEN's memberships (server-side resolution),
never from the path; a path id outside the caller's tenant yields 404 + an
audit probe row (BR-01).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.errors import ConflictError, NotFoundError
from ..core.tenant import TenantContext
from ..db.models import OrgUser, Role, StaffInvitation, Store, StoreSetting, StoreUser
from ..db.repository import AuditRepository, OrgRepository, UserRepository
from ..modules.tenancy.invitations import default_expiry, generate_token, hash_token
from ..modules.tenancy.store_code import generate_store_code
from .deps import StaffPrincipal, get_db, require_permission, staff_principal

router = APIRouter(prefix="/admin", tags=["admin"])


def _ctx_for(principal: StaffPrincipal, org_id: uuid.UUID | None) -> TenantContext:
    """Server-side scope: only orgs the caller is a member of (or platform)."""
    return TenantContext(
        organization_id=str(org_id) if org_id is not None else None,
        user_id=str(principal.user.id),
    )


async def _resolve_org_scope(
    db: AsyncSession, principal: StaffPrincipal, org_id: uuid.UUID
) -> uuid.UUID:
    """404 unless platform admin or org member (never 403 — BR-01)."""
    if principal.user.is_platform_admin:
        return org_id
    from ..db.models import OrgUser

    member = (
        await db.execute(
            select(OrgUser.id).where(
                OrgUser.organization_id == org_id,
                OrgUser.user_id == principal.user.id,
                OrgUser.revoked_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise NotFoundError()
    return org_id


async def _audit_probe(
    db: AsyncSession,
    request: Request,
    org_id: uuid.UUID | None,
    target: str,
    store_id: uuid.UUID | None = None,
) -> None:
    """Cross-tenant attempt record (T-TEN-03 asserts these rows exist)."""
    audit = AuditRepository(db)
    await audit.add(
        action="tenant.cross_tenant_denied",
        actor_type="user",
        organization_id=org_id,
        store_id=store_id,
        target_type=target,
        target_id=store_id if store_id is not None else org_id,
        request_id=getattr(request.state, "request_id", None),
        ip=request.client.host if request.client else None,
    )
    await db.commit()


@router.get("/orgs/{org_id}/stores")
async def list_org_stores(
    org_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("stores:manage"))],
) -> dict[str, Any]:

    try:
        org = await _resolve_org_scope(db, principal, org_id)
    except NotFoundError:
        await _audit_probe(db, request, org_id, "organization")
        raise
    ctx = _ctx_for(principal, org)
    repo = OrgRepository(db, ctx)
    stores = await repo.list_stores()
    return {
        "organization_id": str(org),
        "stores": [
            {
                "id": str(s.id),
                "name": s.name,
                "slug": s.slug,
                "store_code": s.store_code,
                "is_active": s.is_active,
            }
            for s in stores
        ],
    }


@router.get("/stores/{store_id}/users")
async def list_store_users(
    store_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> dict[str, Any]:
    try:
        store = await db.get(Store, store_id)
        if store is None:
            raise NotFoundError()
        org = await _resolve_org_scope(db, principal, store.organization_id)
    except NotFoundError:
        # probe records the STORE's real org (never the caller's) with
        # store_id attached; org may legitimately be unknown -> FK-safe null
        await _audit_probe(
            db,
            request,
            org_id=store.organization_id if store is not None else None,
            target="store",
            store_id=store_id,
        )
        raise
    ctx = _ctx_for(principal, org)
    repo = UserRepository(db, ctx)
    staff = await repo.store_staff(store_id)
    return {
        "store_id": str(store_id),
        "users": [{"id": str(u.id), "email": u.email, "full_name": u.full_name} for u in staff],
    }


# --- Stage 1A: Store CRUD ------------------------------------------------
SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class StoreCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    slug: str = Field(
        ...,
        min_length=2,
        max_length=100,
        pattern=SLUG_PATTERN,
    )
    address: str | None = None
    gps_lat: float | None = None
    gps_lng: float | None = None
    phone: str | None = None
    whatsapp: str | None = None
    opening_hours: dict[str, Any] | None = None
    welcome_text: str | None = None
    banner_url: str | None = None
    announcement: str | None = None


class StoreUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=200)
    address: str | None = None
    gps_lat: float | None = None
    gps_lng: float | None = None
    phone: str | None = None
    whatsapp: str | None = None
    opening_hours: dict[str, Any] | None = None
    welcome_text: str | None = None
    banner_url: str | None = None
    announcement: str | None = None
    is_active: bool | None = None


async def _resolve_caller_org(
    db: AsyncSession, principal: StaffPrincipal, org_id: uuid.UUID | None = None
) -> uuid.UUID:
    from ..db.models import OrgUser

    if org_id is not None:
        return await _resolve_org_scope(db, principal, org_id)
    found = await db.scalar(
        select(OrgUser.organization_id)
        .where(
            OrgUser.user_id == principal.user.id,
            OrgUser.revoked_at.is_(None),
        )
        .limit(1)
    )
    if found is None:
        raise NotFoundError()
    return await _resolve_org_scope(db, principal, found)


async def _record_store_audit(
    db: AsyncSession,
    request: Request,
    action: str,
    org_id: uuid.UUID,
    store_id: uuid.UUID,
) -> None:
    audit = AuditRepository(db)
    await audit.add(
        action=action,
        actor_type="user",
        organization_id=org_id,
        store_id=store_id,
        target_type="store",
        target_id=store_id,
        request_id=getattr(request.state, "request_id", None),
        ip=request.client.host if request.client else None,
    )


@router.get("/stores")
async def list_stores(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("stores:manage"))],
    organization_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    if principal.user.is_platform_admin and organization_id is None:
        stores: list[Store] = list(
            (
                await db.scalars(select(Store).where(Store.is_active.is_(True)))
            ).all()
        )
        return {
            "organization_id": None,
            "stores": [
                {
                    "id": str(s.id),
                    "name": s.name,
                    "slug": s.slug,
                    "store_code": s.store_code,
                    "is_active": s.is_active,
                }
                for s in stores
            ],
        }
    try:
        org_id = await _resolve_caller_org(db, principal, organization_id)
    except NotFoundError:
        if organization_id is not None:
            await _audit_probe(db, request, organization_id, "organization")
        raise
    ctx = _ctx_for(principal, org_id)
    repo = OrgRepository(db, ctx)
    active_stores = [s for s in await repo.list_stores() if s.is_active]
    return {
        "organization_id": str(org_id),
        "stores": [
            {
                "id": str(s.id),
                "name": s.name,
                "slug": s.slug,
                "store_code": s.store_code,
                "is_active": s.is_active,
            }
            for s in active_stores
        ],
    }


@router.post("/stores", status_code=201)
async def create_store(
    payload: StoreCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("stores:manage"))],
) -> dict[str, Any]:
    org_id = await _resolve_caller_org(db, principal, None)
    existing = await db.scalar(select(Store.id).where(Store.slug == payload.slug))
    if existing is not None:
        raise ConflictError("SLUG_CONFLICT", "Store slug already exists")
    code = await generate_store_code(db)
    store = Store(
        id=uuid.uuid4(),
        organization_id=org_id,
        name=payload.name,
        slug=payload.slug,
        store_code=code,
        address=payload.address,
        gps_lat=payload.gps_lat,
        gps_lng=payload.gps_lng,
        phone=payload.phone,
        whatsapp=payload.whatsapp,
        opening_hours=payload.opening_hours,
        welcome_text=payload.welcome_text,
        banner_url=payload.banner_url,
        announcement=payload.announcement,
        is_active=True,
    )
    db.add(store)
    db.add(StoreSetting(store_id=store.id))
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise ConflictError("SLUG_CONFLICT", "Store slug already exists") from None
    await _record_store_audit(db, request, "store.create", org_id, store.id)
    await db.commit()
    await db.refresh(store)
    return {
        "id": str(store.id),
        "organization_id": str(store.organization_id),
        "name": store.name,
        "slug": store.slug,
        "store_code": store.store_code,
        "is_active": store.is_active,
    }


@router.get("/stores/{store_id}")
async def get_store(
    store_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("stores:manage"))],
) -> dict[str, Any]:
    store = await db.get(Store, store_id)
    if store is None or not store.is_active:
        raise NotFoundError()
    try:
        await _resolve_org_scope(db, principal, store.organization_id)
    except NotFoundError:
        await _audit_probe(db, request, store.organization_id, "store", store_id=store_id)
        raise
    return {
        "id": str(store.id),
        "organization_id": str(store.organization_id),
        "name": store.name,
        "slug": store.slug,
        "store_code": store.store_code,
        "address": store.address,
        "phone": store.phone,
        "whatsapp": store.whatsapp,
        "is_active": store.is_active,
    }


@router.patch("/stores/{store_id}")
async def update_store(
    store_id: uuid.UUID,
    payload: StoreUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("stores:manage"))],
) -> dict[str, Any]:
    store = await db.get(Store, store_id)
    if store is None or not store.is_active:
        raise NotFoundError()
    try:
        await _resolve_org_scope(db, principal, store.organization_id)
    except NotFoundError:
        await _audit_probe(db, request, store.organization_id, "store", store_id=store_id)
        raise
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(store, field, value)
    await _record_store_audit(db, request, "store.update", store.organization_id, store.id)
    await db.commit()
    await db.refresh(store)
    return {"id": str(store.id), "store_code": store.store_code, "name": store.name}


@router.delete("/stores/{store_id}", status_code=204)
async def delete_store(
    store_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("stores:manage"))],
) -> None:
    store = await db.get(Store, store_id)
    if store is None or not store.is_active:
        raise NotFoundError()
    try:
        await _resolve_org_scope(db, principal, store.organization_id)
    except NotFoundError:
        await _audit_probe(db, request, store.organization_id, "store", store_id=store_id)
        raise
    store.is_active = False
    await _record_store_audit(db, request, "store.delete", store.organization_id, store.id)
    await db.commit()


# --- Stage 1B: Staff Invitations ----------------------------------------
class InvitationCreate(BaseModel):
    invitee_email: str = Field(..., min_length=3, max_length=320)
    role_code: str = Field(..., min_length=2, max_length=50)
    store_id: uuid.UUID | None = None


class InvitationAccept(BaseModel):
    token: str = Field(..., min_length=10, max_length=200)


async def _resolve_role(db: AsyncSession, role_code: str) -> Role:
    role = await db.scalar(select(Role).where(Role.code == role_code))
    if role is None:
        raise NotFoundError()
    return role


@router.post("/invitations", status_code=201)
async def create_invitation(
    payload: InvitationCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> dict[str, Any]:
    org_id = await _resolve_caller_org(db, principal, None)
    role = await _resolve_role(db, payload.role_code)

    if payload.store_id is not None:
        store = await db.get(Store, payload.store_id)
        if store is None or store.organization_id != org_id or not store.is_active:
            raise NotFoundError()

    raw_token, token_hash = generate_token()
    inv = StaffInvitation(
        id=uuid.uuid4(),
        organization_id=org_id,
        store_id=payload.store_id,
        role_id=role.id,
        invitee_email=payload.invitee_email.strip().lower(),
        token_hash=token_hash,
        invited_by=principal.user.id,
        expires_at=default_expiry(),
    )
    db.add(inv)
    await db.flush()

    audit = AuditRepository(db)
    await audit.add(
        action="invitation.create",
        actor_type="user",
        organization_id=org_id,
        store_id=payload.store_id,
        target_type="invitation",
        target_id=inv.id,
        request_id=getattr(request.state, "request_id", None),
        ip=request.client.host if request.client else None,
    )
    await db.commit()
    await db.refresh(inv)
    return {
        "id": str(inv.id),
        "invitee_email": inv.invitee_email,
        "role_code": role.code,
        "store_id": str(inv.store_id) if inv.store_id else None,
        "token": raw_token,
        "expires_at": inv.expires_at.isoformat(),
    }


@router.get("/invitations")
async def list_invitations(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> dict[str, Any]:
    try:
        org_id = await _resolve_caller_org(db, principal, None)
    except NotFoundError:
        raise
    rows = (
        await db.execute(
            select(StaffInvitation, Role.code)
            .join(Role, Role.id == StaffInvitation.role_id)
            .where(StaffInvitation.organization_id == org_id)
            .order_by(StaffInvitation.created_at.desc())
        )
    ).all()
    return {
        "organization_id": str(org_id),
        "invitations": [
            {
                "id": str(inv.id),
                "invitee_email": inv.invitee_email,
                "role_code": code,
                "store_id": str(inv.store_id) if inv.store_id else None,
                "expires_at": inv.expires_at.isoformat(),
                "accepted_at": inv.accepted_at.isoformat() if inv.accepted_at else None,
                "revoked_at": inv.revoked_at.isoformat() if inv.revoked_at else None,
            }
            for inv, code in rows
        ],
    }


@router.delete("/invitations/{invitation_id}", status_code=204)
async def revoke_invitation(
    invitation_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> None:
    inv = await db.get(StaffInvitation, invitation_id)
    if inv is None or inv.organization_id is None:
        raise NotFoundError()
    try:
        await _resolve_org_scope(db, principal, inv.organization_id)
    except NotFoundError:
        await _audit_probe(db, request, inv.organization_id, "invitation")
        raise
    inv.revoked_at = datetime.now(UTC)
    await db.commit()


@router.post("/invitations/accept")
async def accept_invitation(
    payload: InvitationAccept,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(staff_principal)],
) -> dict[str, Any]:
    digest = hash_token(payload.token)
    inv = await db.scalar(
        select(StaffInvitation).where(StaffInvitation.token_hash == digest)
    )
    if inv is None:
        raise NotFoundError()
    now = datetime.now(UTC)
    if inv.revoked_at is not None:
        raise ConflictError("INVITATION_REVOKED", "Invitation has been revoked")
    if inv.accepted_at is not None:
        raise ConflictError("INVITATION_ALREADY_ACCEPTED", "Invitation already accepted")
    if inv.expires_at < now:
        raise ConflictError("INVITATION_EXPIRED", "Invitation has expired")
    if principal.user.email and principal.user.email.lower() != inv.invitee_email:
        raise ConflictError("INVITATION_EMAIL_MISMATCH", "Invitation belongs to another email")

    if inv.store_id is not None:
        existing_store = await db.scalar(
            select(StoreUser.id).where(
                StoreUser.store_id == inv.store_id,
                StoreUser.user_id == principal.user.id,
                StoreUser.revoked_at.is_(None),
            )
        )
        if existing_store is None:
            db.add(
                StoreUser(
                    id=uuid.uuid4(),
                    store_id=inv.store_id,
                    user_id=principal.user.id,
                    role_id=inv.role_id,
                )
            )
    else:
        existing_org = await db.scalar(
            select(OrgUser.id).where(
                OrgUser.organization_id == inv.organization_id,
                OrgUser.user_id == principal.user.id,
                OrgUser.revoked_at.is_(None),
            )
        )
        if existing_org is None:
            db.add(
                OrgUser(
                    id=uuid.uuid4(),
                    organization_id=inv.organization_id,
                    user_id=principal.user.id,
                    role_id=inv.role_id,
                )
            )

    inv.accepted_at = now
    inv.accepted_by = principal.user.id
    await db.commit()
    return {"accepted": True, "invitation_id": str(inv.id)}
