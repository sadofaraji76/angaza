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
from ..db.models import (
    Category,
    HardwareAsset,
    HardwareAssetStatus,
    Inventory,
    InventoryAdjustment,
    OrgUser,
    Product,
    Role,
    RoleScope,
    StaffInvitation,
    Store,
    StoreSetting,
    StoreUser,
    User,
)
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


# --- Stage 2: Hardware Assets --------------------------------------------
class HardwareAssetCreate(BaseModel):
    serial_number: str = Field(..., min_length=3, max_length=200)
    model: str = Field(..., min_length=1, max_length=200)
    manufacturer: str = Field(..., min_length=1, max_length=200)
    purchased_at: datetime | None = None
    cost_cents: int | None = Field(None, ge=0)
    currency: str = Field("TZS", min_length=3, max_length=3)
    warranty_expires_at: datetime | None = None
    notes: str | None = None


class HardwareAssetUpdate(BaseModel):
    model: str | None = Field(None, min_length=1, max_length=200)
    manufacturer: str | None = Field(None, min_length=1, max_length=200)
    purchased_at: datetime | None = None
    cost_cents: int | None = Field(None, ge=0)
    currency: str | None = Field(None, min_length=3, max_length=3)
    warranty_expires_at: datetime | None = None
    notes: str | None = None
    financed_to_store_id: uuid.UUID | None = None
    financed_amount_cents: int | None = Field(None, ge=0)
    financed_until: datetime | None = None
    financing_terms: dict[str, Any] | None = None


class HardwareAssetDeploy(BaseModel):
    store_id: uuid.UUID


class HardwareAssetPair(BaseModel):
    camera_id: uuid.UUID


async def _resolve_org_store_ids(
    db: AsyncSession, principal: StaffPrincipal
) -> list[uuid.UUID]:
    """Store IDs belonging to the caller's org (empty for platform_admin)."""
    if principal.user.is_platform_admin:
        return []
    org_id = await _resolve_caller_org(db, principal, None)
    rows = await db.scalars(select(Store.id).where(Store.organization_id == org_id))
    return list(rows)


async def _get_hardware_asset_scoped(
    db: AsyncSession,
    principal: StaffPrincipal,
    asset_id: uuid.UUID,
) -> HardwareAsset:
    """Fetch a hardware asset; 404 if it does not exist or is out of tenant scope."""
    asset = await db.get(HardwareAsset, asset_id)
    if asset is None:
        raise NotFoundError()
    if not principal.user.is_platform_admin:
        org_id = await _resolve_caller_org(db, principal, None)
        store_ids = await _resolve_org_store_ids(db, principal)
        owned = (
            (asset.organization_id is not None and asset.organization_id == org_id)
            or (asset.store_id is not None and asset.store_id in store_ids)
            or (
                asset.financed_to_store_id is not None
                and asset.financed_to_store_id in store_ids
            )
        )
        if not owned:
            raise NotFoundError()
    return asset


async def _audit_hardware(
    db: AsyncSession,
    request: Request,
    action: str,
    asset: HardwareAsset,
) -> None:
    audit = AuditRepository(db)
    await audit.add(
        action=action,
        actor_type="user",
        organization_id=asset.organization_id,
        store_id=asset.store_id,
        target_type="hardware_asset",
        target_id=asset.id,
        request_id=getattr(request.state, "request_id", None),
        ip=request.client.host if request.client else None,
    )


@router.post("/hardware-assets", status_code=201)
async def create_hardware_asset(
    payload: HardwareAssetCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("hardware:manage"))],
) -> dict[str, Any]:
    existing = await db.scalar(
        select(HardwareAsset.id).where(HardwareAsset.serial_number == payload.serial_number)
    )
    if existing is not None:
        raise ConflictError("SERIAL_CONFLICT", "Serial number already exists")

    if principal.user.is_platform_admin:
        org_id_create: uuid.UUID | None = None
    else:
        org_id_create = await _resolve_caller_org(db, principal, None)

    asset = HardwareAsset(
        id=uuid.uuid4(),
        serial_number=payload.serial_number,
        model=payload.model,
        manufacturer=payload.manufacturer,
        organization_id=org_id_create,
        store_id=None,
        camera_id=None,
        purchased_at=payload.purchased_at,
        cost_cents=payload.cost_cents,
        currency=payload.currency,
        warranty_expires_at=payload.warranty_expires_at,
        status=HardwareAssetStatus.in_stock.value,
        notes=payload.notes,
    )
    db.add(asset)
    await db.flush()
    await _audit_hardware(db, request, "hardware_asset.create", asset)
    await db.commit()
    await db.refresh(asset)
    return _hardware_asset_dict(asset)


def _hardware_asset_dict(a: HardwareAsset) -> dict[str, Any]:
    return {
        "id": str(a.id),
        "serial_number": a.serial_number,
        "model": a.model,
        "manufacturer": a.manufacturer,
        "organization_id": str(a.organization_id) if a.organization_id else None,
        "store_id": str(a.store_id) if a.store_id else None,
        "camera_id": str(a.camera_id) if a.camera_id else None,
        "status": a.status,
        "purchased_at": a.purchased_at.isoformat() if a.purchased_at else None,
        "cost_cents": a.cost_cents,
        "currency": a.currency,
        "warranty_expires_at": a.warranty_expires_at.isoformat() if a.warranty_expires_at else None,
        "financed_to_store_id": str(a.financed_to_store_id) if a.financed_to_store_id else None,
        "financed_amount_cents": a.financed_amount_cents,
        "financed_until": a.financed_until.isoformat() if a.financed_until else None,
        "financing_terms": a.financing_terms,
        "notes": a.notes,
    }


@router.get("/hardware-assets")
async def list_hardware_assets(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("hardware:manage"))],
    status_filter: str | None = None,
    store_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    stmt = select(HardwareAsset).where(HardwareAsset.deleted_at.is_(None))
    if not principal.user.is_platform_admin:
        store_ids = await _resolve_org_store_ids(db, principal)
        org_id_list = await _resolve_caller_org(db, principal, None)
        from sqlalchemy import or_ as _or
        stmt = stmt.where(
            _or(
                HardwareAsset.organization_id == org_id_list,
                HardwareAsset.store_id.in_(store_ids),
                HardwareAsset.financed_to_store_id.in_(store_ids),
            )
        )
    if status_filter:
        stmt = stmt.where(HardwareAsset.status == status_filter)
    if store_id:
        stmt = stmt.where(HardwareAsset.store_id == store_id)
    stmt = stmt.order_by(HardwareAsset.created_at.desc())
    assets = (await db.scalars(stmt)).all()
    return {"assets": [_hardware_asset_dict(a) for a in assets]}


@router.get("/hardware-assets/{asset_id}")
async def get_hardware_asset(
    asset_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("hardware:manage"))],
) -> dict[str, Any]:
    try:
        asset = await _get_hardware_asset_scoped(db, principal, asset_id)
    except NotFoundError:
        await _audit_probe(db, request, None, "hardware_asset", store_id=None)
        raise
    return _hardware_asset_dict(asset)


@router.patch("/hardware-assets/{asset_id}")
async def update_hardware_asset(
    asset_id: uuid.UUID,
    payload: HardwareAssetUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("hardware:manage"))],
) -> dict[str, Any]:
    try:
        asset = await _get_hardware_asset_scoped(db, principal, asset_id)
    except NotFoundError:
        await _audit_probe(db, request, None, "hardware_asset")
        raise

    update_data = payload.model_dump(exclude_unset=True)
    if "financed_to_store_id" in update_data and update_data["financed_to_store_id"] is not None:
        store = await db.get(Store, update_data["financed_to_store_id"])
        if store is None:
            raise NotFoundError()
        if not principal.user.is_platform_admin:
            store_ids = await _resolve_org_store_ids(db, principal)
            if store.id not in store_ids:
                raise NotFoundError()

    for field, value in update_data.items():
        setattr(asset, field, value)
    await _audit_hardware(db, request, "hardware_asset.update", asset)
    await db.commit()
    await db.refresh(asset)
    return _hardware_asset_dict(asset)


@router.post("/hardware-assets/{asset_id}/deploy")
async def deploy_hardware_asset(
    asset_id: uuid.UUID,
    payload: HardwareAssetDeploy,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("hardware:manage"))],
) -> dict[str, Any]:
    try:
        asset = await _get_hardware_asset_scoped(db, principal, asset_id)
    except NotFoundError:
        await _audit_probe(db, request, None, "hardware_asset")
        raise

    if asset.status not in (HardwareAssetStatus.in_stock.value, HardwareAssetStatus.returned.value):
        raise ConflictError(
            "HARDWARE_INVALID_TRANSITION",
            f"Cannot deploy asset in status {asset.status}",
        )
    store = await db.get(Store, payload.store_id)
    if store is None or not store.is_active:
        raise NotFoundError()
    if not principal.user.is_platform_admin:
        store_ids = await _resolve_org_store_ids(db, principal)
        if store.id not in store_ids:
            raise NotFoundError()
    asset.store_id = store.id
    asset.status = HardwareAssetStatus.deployed.value
    await _audit_hardware(db, request, "hardware_asset.deploy", asset)
    await db.commit()
    await db.refresh(asset)
    return _hardware_asset_dict(asset)


@router.post("/hardware-assets/{asset_id}/return")
async def return_hardware_asset(
    asset_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("hardware:manage"))],
) -> dict[str, Any]:
    try:
        asset = await _get_hardware_asset_scoped(db, principal, asset_id)
    except NotFoundError:
        await _audit_probe(db, request, None, "hardware_asset")
        raise
    if asset.status != HardwareAssetStatus.deployed.value:
        raise ConflictError(
            "HARDWARE_INVALID_TRANSITION",
            f"Cannot return asset in status {asset.status}",
        )
    asset.store_id = None
    asset.status = HardwareAssetStatus.returned.value
    await _audit_hardware(db, request, "hardware_asset.return", asset)
    await db.commit()
    await db.refresh(asset)
    return _hardware_asset_dict(asset)


@router.post("/hardware-assets/{asset_id}/retire")
async def retire_hardware_asset(
    asset_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("hardware:manage"))],
) -> dict[str, Any]:
    try:
        asset = await _get_hardware_asset_scoped(db, principal, asset_id)
    except NotFoundError:
        await _audit_probe(db, request, None, "hardware_asset")
        raise
    if asset.status not in (
        HardwareAssetStatus.in_stock.value,
        HardwareAssetStatus.returned.value,
    ):
        raise ConflictError(
            "HARDWARE_INVALID_TRANSITION",
            f"Cannot retire asset in status {asset.status}",
        )
    asset.status = HardwareAssetStatus.retired.value
    await _audit_hardware(db, request, "hardware_asset.retire", asset)
    await db.commit()
    await db.refresh(asset)
    return _hardware_asset_dict(asset)


@router.post("/hardware-assets/{asset_id}/pair")
async def pair_hardware_asset(
    asset_id: uuid.UUID,
    payload: HardwareAssetPair,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("hardware:manage"))],
) -> dict[str, Any]:
    try:
        asset = await _get_hardware_asset_scoped(db, principal, asset_id)
    except NotFoundError:
        await _audit_probe(db, request, None, "hardware_asset")
        raise
    if asset.status != HardwareAssetStatus.deployed.value or asset.store_id is None:
        raise ConflictError(
            "HARDWARE_INVALID_TRANSITION",
            "Asset must be deployed to a store before pairing",
        )
    if asset.camera_id is not None:
        raise ConflictError(
            "HARDWARE_ALREADY_PAIRED",
            "Asset is already paired",
        )
    # Camera must exist and belong to the same store (imported lazily)
    from ..modules.cameras.models import Camera

    camera = await db.get(Camera, payload.camera_id)
    if camera is None:
        raise NotFoundError()
    if camera.store_id != asset.store_id:
        raise ConflictError(
            "HARDWARE_CAMERA_STORE_MISMATCH",
            "Camera does not belong to the asset's store",
        )
    asset.camera_id = camera.id
    await _audit_hardware(db, request, "hardware_asset.pair", asset)
    await db.commit()
    await db.refresh(asset)
    return _hardware_asset_dict(asset)


# --- Stage 1C: Role Assignment & Scope Enforcement ------------------------
class MembershipCreate(BaseModel):
    user_id: uuid.UUID
    role_code: str = Field(..., min_length=2, max_length=50)


class MembershipUpdate(BaseModel):
    role_code: str = Field(..., min_length=2, max_length=50)


async def _has_store_scope(
    db: AsyncSession, principal: StaffPrincipal, store: Store
) -> bool:
    if principal.user.is_platform_admin:
        return True
    org_member = await db.scalar(
        select(OrgUser.id).where(
            OrgUser.organization_id == store.organization_id,
            OrgUser.user_id == principal.user.id,
            OrgUser.revoked_at.is_(None),
        )
    )
    if org_member is not None:
        return True
    store_member = await db.scalar(
        select(StoreUser.id).where(
            StoreUser.store_id == store.id,
            StoreUser.user_id == principal.user.id,
            StoreUser.revoked_at.is_(None),
        )
    )
    return store_member is not None


async def _resolve_role_for_scope(
    db: AsyncSession, role_code: str, expected_scope: RoleScope
) -> Role:
    role = await db.scalar(select(Role).where(Role.code == role_code))
    if role is None:
        raise NotFoundError()
    if role.scope != expected_scope:
        raise ConflictError(
            "ROLE_SCOPE_MISMATCH",
            f"Role {role_code} has scope {role.scope}, expected {expected_scope}",
        )
    return role


async def _audit_membership(
    db: AsyncSession,
    request: Request,
    action: str,
    organization_id: uuid.UUID | None,
    store_id: uuid.UUID | None,
    target_user_id: uuid.UUID,
) -> None:
    audit = AuditRepository(db)
    await audit.add(
        action=action,
        actor_type="user",
        organization_id=organization_id,
        store_id=store_id,
        target_type="user",
        target_id=target_user_id,
        request_id=getattr(request.state, "request_id", None),
        ip=request.client.host if request.client else None,
    )


# --- Org user management -------------------------------------------------
@router.get("/orgs/{org_id}/users")
async def list_org_users(
    org_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> dict[str, Any]:
    try:
        await _resolve_org_scope(db, principal, org_id)
    except NotFoundError:
        await _audit_probe(db, request, org_id, "organization")
        raise
    rows = (
        await db.execute(
            select(OrgUser, User, Role.code)
            .join(User, User.id == OrgUser.user_id)
            .join(Role, Role.id == OrgUser.role_id)
            .where(
                OrgUser.organization_id == org_id,
                OrgUser.revoked_at.is_(None),
            )
        )
    ).all()
    return {
        "organization_id": str(org_id),
        "users": [
            {
                "membership_id": str(ou.id),
                "user_id": str(ou.user_id),
                "email": u.email,
                "full_name": u.full_name,
                "role_code": role_code,
                "assigned_at": ou.assigned_at.isoformat() if ou.assigned_at else None,
            }
            for ou, u, role_code in rows
        ],
    }


@router.post("/orgs/{org_id}/users", status_code=201)
async def assign_org_role(
    org_id: uuid.UUID,
    payload: MembershipCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> dict[str, Any]:
    try:
        await _resolve_org_scope(db, principal, org_id)
    except NotFoundError:
        await _audit_probe(db, request, org_id, "organization")
        raise
    role = await _resolve_role_for_scope(db, payload.role_code, RoleScope.org)
    user = await db.get(User, payload.user_id)
    if user is None:
        raise NotFoundError()
    existing = await db.scalar(
        select(OrgUser.id).where(
            OrgUser.organization_id == org_id,
            OrgUser.user_id == payload.user_id,
            OrgUser.revoked_at.is_(None),
        )
    )
    if existing is not None:
        raise ConflictError(
            "MEMBERSHIP_CONFLICT",
            "User already has an active membership in this organization",
        )
    membership = OrgUser(
        id=uuid.uuid4(),
        organization_id=org_id,
        user_id=payload.user_id,
        role_id=role.id,
    )
    db.add(membership)
    await _audit_membership(db, request, "role.assign", org_id, None, payload.user_id)
    await db.commit()
    await db.refresh(membership)
    return {
        "membership_id": str(membership.id),
        "organization_id": str(org_id),
        "user_id": str(payload.user_id),
        "role_code": role.code,
    }


@router.patch("/orgs/{org_id}/users/{user_id}")
async def update_org_role(
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: MembershipUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> dict[str, Any]:
    try:
        await _resolve_org_scope(db, principal, org_id)
    except NotFoundError:
        await _audit_probe(db, request, org_id, "organization")
        raise
    role = await _resolve_role_for_scope(db, payload.role_code, RoleScope.org)
    membership = await db.scalar(
        select(OrgUser).where(
            OrgUser.organization_id == org_id,
            OrgUser.user_id == user_id,
            OrgUser.revoked_at.is_(None),
        )
    )
    if membership is None:
        raise NotFoundError()
    membership.role_id = role.id
    await _audit_membership(db, request, "role.update", org_id, None, user_id)
    await db.commit()
    await db.refresh(membership)
    return {
        "membership_id": str(membership.id),
        "organization_id": str(org_id),
        "user_id": str(user_id),
        "role_code": role.code,
    }


@router.delete("/orgs/{org_id}/users/{user_id}", status_code=204)
async def revoke_org_role(
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> None:
    try:
        await _resolve_org_scope(db, principal, org_id)
    except NotFoundError:
        await _audit_probe(db, request, org_id, "organization")
        raise
    membership = await db.scalar(
        select(OrgUser).where(
            OrgUser.organization_id == org_id,
            OrgUser.user_id == user_id,
            OrgUser.revoked_at.is_(None),
        )
    )
    if membership is None:
        raise NotFoundError()
    membership.revoked_at = datetime.now(UTC)
    await _audit_membership(db, request, "role.revoke", org_id, None, user_id)
    await db.commit()


# --- Store user management ------------------------------------------------
@router.post("/stores/{store_id}/users", status_code=201)
async def assign_store_role(
    store_id: uuid.UUID,
    payload: MembershipCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> dict[str, Any]:
    store = await db.get(Store, store_id)
    if store is None:
        raise NotFoundError()
    if not await _has_store_scope(db, principal, store):
        await _audit_probe(db, request, store.organization_id, "store", store_id=store_id)
        raise NotFoundError()
    role = await _resolve_role_for_scope(db, payload.role_code, RoleScope.store)
    user = await db.get(User, payload.user_id)
    if user is None:
        raise NotFoundError()
    existing = await db.scalar(
        select(StoreUser.id).where(
            StoreUser.store_id == store_id,
            StoreUser.user_id == payload.user_id,
            StoreUser.revoked_at.is_(None),
        )
    )
    if existing is not None:
        raise ConflictError(
            "MEMBERSHIP_CONFLICT",
            "User already has an active membership in this store",
        )
    membership = StoreUser(
        id=uuid.uuid4(),
        store_id=store_id,
        user_id=payload.user_id,
        role_id=role.id,
    )
    db.add(membership)
    await _audit_membership(
        db, request, "role.assign", store.organization_id, store_id, payload.user_id
    )
    await db.commit()
    await db.refresh(membership)
    return {
        "membership_id": str(membership.id),
        "store_id": str(store_id),
        "user_id": str(payload.user_id),
        "role_code": role.code,
    }


@router.patch("/stores/{store_id}/users/{user_id}")
async def update_store_role(
    store_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: MembershipUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> dict[str, Any]:
    store = await db.get(Store, store_id)
    if store is None:
        raise NotFoundError()
    if not await _has_store_scope(db, principal, store):
        await _audit_probe(db, request, store.organization_id, "store", store_id=store_id)
        raise NotFoundError()
    role = await _resolve_role_for_scope(db, payload.role_code, RoleScope.store)
    membership = await db.scalar(
        select(StoreUser).where(
            StoreUser.store_id == store_id,
            StoreUser.user_id == user_id,
            StoreUser.revoked_at.is_(None),
        )
    )
    if membership is None:
        raise NotFoundError()
    membership.role_id = role.id
    await _audit_membership(db, request, "role.update", store.organization_id, store_id, user_id)
    await db.commit()
    await db.refresh(membership)
    return {
        "membership_id": str(membership.id),
        "store_id": str(store_id),
        "user_id": str(user_id),
        "role_code": role.code,
    }


@router.delete("/stores/{store_id}/users/{user_id}", status_code=204)
async def revoke_store_role(
    store_id: uuid.UUID,
    user_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("users:manage"))],
) -> None:
    store = await db.get(Store, store_id)
    if store is None:
        raise NotFoundError()
    if not await _has_store_scope(db, principal, store):
        await _audit_probe(db, request, store.organization_id, "store", store_id=store_id)
        raise NotFoundError()
    membership = await db.scalar(
        select(StoreUser).where(
            StoreUser.store_id == store_id,
            StoreUser.user_id == user_id,
            StoreUser.revoked_at.is_(None),
        )
    )
    if membership is None:
        raise NotFoundError()
    membership.revoked_at = datetime.now(UTC)
    await _audit_membership(db, request, "role.revoke", store.organization_id, store_id, user_id)
    await db.commit()


# --- Stage 2: Catalog & Inventory ----------------------------------------
class CategoryCreate(BaseModel):
    name_sw: str = Field(..., min_length=1, max_length=200)
    name_en: str = Field(..., min_length=1, max_length=200)
    parent_id: uuid.UUID | None = None
    display_order: int = 0


class CategoryUpdate(BaseModel):
    name_sw: str | None = Field(None, min_length=1, max_length=200)
    name_en: str | None = Field(None, min_length=1, max_length=200)
    display_order: int | None = None
    is_active: bool | None = None


class ProductCreate(BaseModel):
    category_id: uuid.UUID | None = None
    sku: str = Field(..., min_length=1, max_length=100)
    name_sw: str = Field(..., min_length=1, max_length=200)
    name_en: str = Field(..., min_length=1, max_length=200)
    description_sw: str | None = None
    description_en: str | None = None
    price_cents: int = Field(..., ge=0)
    currency: str = Field("TZS", min_length=3, max_length=3)
    image_url: str | None = None
    is_live_pinnable: bool = True
    initial_quantity: int = Field(0, ge=0)


class ProductUpdate(BaseModel):
    category_id: uuid.UUID | None = None
    name_sw: str | None = Field(None, min_length=1, max_length=200)
    name_en: str | None = Field(None, min_length=1, max_length=200)
    description_sw: str | None = None
    description_en: str | None = None
    price_cents: int | None = Field(None, ge=0)
    image_url: str | None = None
    is_live_pinnable: bool | None = None
    is_active: bool | None = None


class InventoryAdjust(BaseModel):
    delta: int
    reason: str = Field(..., min_length=1, max_length=200)


async def _load_store_for_catalog(
    db: AsyncSession, principal: StaffPrincipal, store_id: uuid.UUID
) -> Store:
    store = await db.get(Store, store_id)
    if store is None or not store.is_active:
        raise NotFoundError()
    if not await _has_store_scope(db, principal, store):
        raise NotFoundError()
    return store


@router.post("/stores/{store_id}/categories", status_code=201)
async def create_category(
    store_id: uuid.UUID,
    payload: CategoryCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:manage"))],
) -> dict[str, Any]:
    await _load_store_for_catalog(db, principal, store_id)
    if payload.parent_id is not None:
        parent = await db.get(Category, payload.parent_id)
        if parent is None or parent.store_id != store_id:
            raise NotFoundError()
        if parent.parent_id is not None:
            raise ConflictError(
                "CATEGORY_DEPTH", "Category nesting depth exceeds 2"
            )
    cat = Category(
        id=uuid.uuid4(),
        store_id=store_id,
        parent_id=payload.parent_id,
        name_sw=payload.name_sw,
        name_en=payload.name_en,
        display_order=payload.display_order,
        is_active=True,
    )
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return {
        "id": str(cat.id),
        "store_id": str(store_id),
        "parent_id": str(cat.parent_id) if cat.parent_id else None,
        "name_sw": cat.name_sw,
        "name_en": cat.name_en,
        "display_order": cat.display_order,
        "is_active": cat.is_active,
    }


@router.get("/stores/{store_id}/categories")
async def list_categories(
    store_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:read"))],
) -> dict[str, Any]:
    await _load_store_for_catalog(db, principal, store_id)
    rows = (
        await db.scalars(
            select(Category)
            .where(Category.store_id == store_id, Category.is_active.is_(True))
            .order_by(Category.display_order, Category.name_en)
        )
    ).all()
    return {
        "store_id": str(store_id),
        "categories": [
            {
                "id": str(c.id),
                "parent_id": str(c.parent_id) if c.parent_id else None,
                "name_sw": c.name_sw,
                "name_en": c.name_en,
                "display_order": c.display_order,
            }
            for c in rows
        ],
    }


@router.patch("/stores/{store_id}/categories/{category_id}")
async def update_category(
    store_id: uuid.UUID,
    category_id: uuid.UUID,
    payload: CategoryUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:manage"))],
) -> dict[str, Any]:
    await _load_store_for_catalog(db, principal, store_id)
    cat = await db.get(Category, category_id)
    if cat is None or cat.store_id != store_id:
        raise NotFoundError()
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(cat, field, value)
    await db.commit()
    await db.refresh(cat)
    return {
        "id": str(cat.id),
        "name_sw": cat.name_sw,
        "name_en": cat.name_en,
        "display_order": cat.display_order,
        "is_active": cat.is_active,
    }


@router.delete("/stores/{store_id}/categories/{category_id}", status_code=204)
async def delete_category(
    store_id: uuid.UUID,
    category_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:manage"))],
) -> None:
    await _load_store_for_catalog(db, principal, store_id)
    cat = await db.get(Category, category_id)
    if cat is None or cat.store_id != store_id:
        raise NotFoundError()
    cat.is_active = False
    await db.commit()


@router.post("/stores/{store_id}/products", status_code=201)
async def create_product(
    store_id: uuid.UUID,
    payload: ProductCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:manage"))],
) -> dict[str, Any]:
    await _load_store_for_catalog(db, principal, store_id)
    if payload.category_id is not None:
        cat = await db.get(Category, payload.category_id)
        if cat is None or cat.store_id != store_id:
            raise NotFoundError()
    existing = await db.scalar(
        select(Product.id).where(
            Product.store_id == store_id, Product.sku == payload.sku
        )
    )
    if existing is not None:
        raise ConflictError("SKU_CONFLICT", "SKU already exists in this store")
    prod = Product(
        id=uuid.uuid4(),
        store_id=store_id,
        category_id=payload.category_id,
        sku=payload.sku,
        name_sw=payload.name_sw,
        name_en=payload.name_en,
        description_sw=payload.description_sw,
        description_en=payload.description_en,
        price_cents=payload.price_cents,
        currency=payload.currency,
        image_url=payload.image_url,
        is_live_pinnable=payload.is_live_pinnable,
        is_active=True,
    )
    db.add(prod)
    await db.flush()
    inv = Inventory(
        product_id=prod.id,
        quantity_on_hand=payload.initial_quantity,
        quantity_reserved=0,
    )
    db.add(inv)
    await db.commit()
    await db.refresh(prod)
    return {
        "id": str(prod.id),
        "store_id": str(store_id),
        "sku": prod.sku,
        "name_sw": prod.name_sw,
        "name_en": prod.name_en,
        "price_cents": prod.price_cents,
        "currency": prod.currency,
        "is_live_pinnable": prod.is_live_pinnable,
        "is_active": prod.is_active,
    }


@router.get("/stores/{store_id}/products")
async def list_products(
    store_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:read"))],
) -> dict[str, Any]:
    await _load_store_for_catalog(db, principal, store_id)
    rows = (
        await db.scalars(
            select(Product)
            .where(Product.store_id == store_id, Product.is_active.is_(True))
            .order_by(Product.name_en)
        )
    ).all()
    return {
        "store_id": str(store_id),
        "products": [
            {
                "id": str(p.id),
                "sku": p.sku,
                "name_sw": p.name_sw,
                "name_en": p.name_en,
                "price_cents": p.price_cents,
                "currency": p.currency,
                "category_id": str(p.category_id) if p.category_id else None,
                "is_live_pinnable": p.is_live_pinnable,
            }
            for p in rows
        ],
    }


@router.patch("/stores/{store_id}/products/{product_id}")
async def update_product(
    store_id: uuid.UUID,
    product_id: uuid.UUID,
    payload: ProductUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:manage"))],
) -> dict[str, Any]:
    await _load_store_for_catalog(db, principal, store_id)
    prod = await db.get(Product, product_id)
    if prod is None or prod.store_id != store_id:
        raise NotFoundError()
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(prod, field, value)
    await db.commit()
    await db.refresh(prod)
    return {
        "id": str(prod.id),
        "sku": prod.sku,
        "name_sw": prod.name_sw,
        "name_en": prod.name_en,
        "price_cents": prod.price_cents,
        "is_live_pinnable": prod.is_live_pinnable,
        "is_active": prod.is_active,
    }


@router.delete("/stores/{store_id}/products/{product_id}", status_code=204)
async def delete_product(
    store_id: uuid.UUID,
    product_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:manage"))],
) -> None:
    await _load_store_for_catalog(db, principal, store_id)
    prod = await db.get(Product, product_id)
    if prod is None or prod.store_id != store_id:
        raise NotFoundError()
    prod.is_active = False
    await db.commit()


@router.get("/stores/{store_id}/inventory")
async def list_inventory(
    store_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("catalog:read"))],
) -> dict[str, Any]:
    await _load_store_for_catalog(db, principal, store_id)
    rows = (
        await db.execute(
            select(Inventory, Product)
            .join(Product, Product.id == Inventory.product_id)
            .where(Product.store_id == store_id, Product.is_active.is_(True))
        )
    ).all()
    return {
        "store_id": str(store_id),
        "inventory": [
            {
                "product_id": str(inv.product_id),
                "sku": prod.sku,
                "name_en": prod.name_en,
                "quantity_on_hand": inv.quantity_on_hand,
                "quantity_reserved": inv.quantity_reserved,
                "available": inv.quantity_on_hand - inv.quantity_reserved,
                "low_stock_threshold": inv.low_stock_threshold,
            }
            for inv, prod in rows
        ],
    }


@router.patch("/stores/{store_id}/inventory/{product_id}")
async def adjust_inventory(
    store_id: uuid.UUID,
    product_id: uuid.UUID,
    payload: InventoryAdjust,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("inventory:manage"))],
) -> dict[str, Any]:
    await _load_store_for_catalog(db, principal, store_id)
    prod = await db.get(Product, product_id)
    if prod is None or prod.store_id != store_id:
        raise NotFoundError()
    inv = await db.scalar(
        select(Inventory)
        .where(Inventory.product_id == product_id)
        .with_for_update()
    )
    if inv is None:
        inv = Inventory(
            product_id=product_id, quantity_on_hand=0, quantity_reserved=0
        )
        db.add(inv)
        await db.flush()
    new_qty = inv.quantity_on_hand + payload.delta
    if new_qty < 0:
        raise ConflictError(
            "INSUFFICIENT_STOCK",
            f"Cannot adjust by {payload.delta}: on_hand is {inv.quantity_on_hand}",
        )
    if new_qty < inv.quantity_reserved:
        raise ConflictError(
            "RESERVED_EXCEEDS_ON_HAND",
            f"New quantity {new_qty} < reserved {inv.quantity_reserved}",
        )
    inv.quantity_on_hand = new_qty
    adj = InventoryAdjustment(
        id=uuid.uuid4(),
        product_id=product_id,
        store_id=store_id,
        delta=payload.delta,
        quantity_after=new_qty,
        reason=payload.reason,
        actor_user_id=principal.user.id,
    )
    db.add(adj)
    await db.commit()
    await db.refresh(inv)
    return {
        "product_id": str(product_id),
        "quantity_on_hand": inv.quantity_on_hand,
        "quantity_reserved": inv.quantity_reserved,
        "available": inv.quantity_on_hand - inv.quantity_reserved,
    }
