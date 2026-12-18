from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.errors import NotFoundError, ServiceUnavailableError
from ..db.models import Store
from ..db.repository import AuditRepository
from ..modules.cameras.models import CameraPreset
from ..modules.cameras.providers import get_camera_provider
from ..modules.cameras.providers.hardware import ProviderNotConfiguredError
from ..modules.cameras.schemas import (
    CameraCreate,
    CameraListResponse,
    CameraPresetCreate,
    CameraPresetListResponse,
    CameraPresetResponse,
    CameraPresetUpdate,
    CameraResponse,
    CameraTestResponse,
    CameraUpdate,
)
from ..modules.cameras.service import CameraPresetService, CameraService
from ..modules.rbac.catalog import permissions_for_role
from ..modules.rbac.service import RBACService
from .deps import StaffPrincipal, get_db, require_permission

router = APIRouter(prefix="/admin", tags=["cameras"])


async def _authorize_store_camera_management(
    db: AsyncSession,
    request: Request,
    principal: StaffPrincipal,
    store_id: uuid.UUID,
) -> Store:
    store = await db.get(Store, store_id)
    allowed = principal.user.is_platform_admin
    if store is not None and not allowed:
        roles = await RBACService(db).roles_for_store(principal.user.id, store_id)
        allowed = any(
            "cameras:manage" in permissions_for_role(role)
            for role in roles
        )
    if store is None or not allowed:
        await AuditRepository(db).add(
            action="tenant.cross_tenant_denied",
            actor_type="user",
            actor_user_id=principal.user.id,
            organization_id=store.organization_id if store else None,
            store_id=store_id if store else None,
            target_type="store",
            target_id=store_id,
            request_id=getattr(request.state, "request_id", None),
            ip=request.client.host if request.client else None,
        )
        await db.commit()
        raise NotFoundError()
    return store


async def _authorize_camera(
    db: AsyncSession,
    request: Request,
    principal: StaffPrincipal,
    camera_id: uuid.UUID,
) -> tuple[Any, Store]:
    camera = await CameraService(db).get(camera_id)
    store = await _authorize_store_camera_management(
        db, request, principal, camera.store_id
    )
    return camera, store


async def _authorize_preset(
    db: AsyncSession,
    request: Request,
    principal: StaffPrincipal,
    preset_id: uuid.UUID,
) -> tuple[CameraPreset, Any, Store]:
    preset = await CameraPresetService(db).get(preset_id)
    camera, store = await _authorize_camera(
        db, request, principal, preset.camera_id
    )
    return preset, camera, store


async def _audit(
    db: AsyncSession,
    request: Request,
    principal: StaffPrincipal,
    *,
    action: str,
    store: Store,
    target_type: str,
    target_id: uuid.UUID,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> None:
    await AuditRepository(db).add(
        action=action,
        actor_type="user",
        actor_user_id=principal.user.id,
        organization_id=store.organization_id,
        store_id=store.id,
        target_type=target_type,
        target_id=target_id,
        before=before,
        after=after,
        request_id=getattr(request.state, "request_id", None),
        ip=request.client.host if request.client else None,
    )
    # Commit the domain mutation and audit record atomically.
    await db.commit()


@router.get("/stores/{store_id}/cameras", response_model=CameraListResponse)
async def list_store_cameras(
    store_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> dict[str, Any]:
    await _authorize_store_camera_management(db, request, principal, store_id)
    cameras = await CameraService(db).list_for_store(store_id)
    return {"store_id": store_id, "cameras": cameras}


@router.post(
    "/stores/{store_id}/cameras",
    response_model=CameraResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_store_camera(
    store_id: uuid.UUID,
    body: CameraCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> Any:
    store = await _authorize_store_camera_management(db, request, principal, store_id)
    camera = await CameraService(db).create(store_id, body)
    await _audit(
        db, request, principal, action="camera.created", store=store,
        target_type="camera", target_id=camera.id,
        after={"name": camera.name, "provider_type": camera.provider_type},
    )
    return camera


@router.patch("/cameras/{camera_id}", response_model=CameraResponse)
async def update_camera(
    camera_id: uuid.UUID,
    body: CameraUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> Any:
    camera, store = await _authorize_camera(db, request, principal, camera_id)
    before = {"name": camera.name, "camera_metadata": camera.camera_metadata}
    updated = await CameraService(db).update(camera_id, body)
    await _audit(
        db, request, principal, action="camera.updated", store=store,
        target_type="camera", target_id=camera_id,
        before=before,
        after={"name": updated.name, "camera_metadata": updated.camera_metadata},
    )
    return updated


@router.delete("/cameras/{camera_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_camera(
    camera_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> None:
    camera, store = await _authorize_camera(db, request, principal, camera_id)
    before = {"name": camera.name, "provider_type": camera.provider_type}
    await CameraService(db).delete(camera_id)
    await _audit(
        db, request, principal, action="camera.deleted", store=store,
        target_type="camera", target_id=camera_id, before=before,
    )


@router.post("/cameras/{camera_id}/test", response_model=CameraTestResponse)
async def test_camera(
    camera_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> dict[str, Any]:
    camera, store = await _authorize_camera(db, request, principal, camera_id)
    provider = get_camera_provider(camera.provider_type)
    try:
        health = await provider.health(camera.id)
    except ProviderNotConfiguredError as exc:
        raise ServiceUnavailableError(
            code='CAMERA_PROVIDER_NOT_CONFIGURED',
            message='The camera hardware provider is not configured.',
        ) from exc
    result = {
        "camera_id": camera.id,
        "provider": health.provider,
        "status": health.status,
        "details": health.details,
    }
    await _audit(
        db, request, principal, action="camera.tested", store=store,
        target_type="camera", target_id=camera_id,
        after={"provider": health.provider, "status": health.status},
    )
    return result


@router.get(
    "/cameras/{camera_id}/presets",
    response_model=CameraPresetListResponse,
)
async def list_camera_presets(
    camera_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> dict[str, Any]:
    await _authorize_camera(db, request, principal, camera_id)
    presets = await CameraPresetService(db).list_for_camera(camera_id)
    return {"camera_id": camera_id, "presets": presets}


@router.post(
    "/cameras/{camera_id}/presets",
    response_model=CameraPresetResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_camera_preset(
    camera_id: uuid.UUID,
    body: CameraPresetCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> Any:
    _camera, store = await _authorize_camera(db, request, principal, camera_id)
    preset = await CameraPresetService(db).create(camera_id, body)
    await _audit(
        db, request, principal, action="camera_preset.created", store=store,
        target_type="camera_preset", target_id=preset.id,
        after={"camera_id": str(camera_id), "name": preset.name},
    )
    return preset


@router.patch("/presets/{preset_id}", response_model=CameraPresetResponse)
async def update_camera_preset(
    preset_id: uuid.UUID,
    body: CameraPresetUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> Any:
    preset, _camera, store = await _authorize_preset(db, request, principal, preset_id)
    before = {"name": preset.name, "settings": preset.settings}
    updated = await CameraPresetService(db).update(preset_id, body)
    await _audit(
        db, request, principal, action="camera_preset.updated", store=store,
        target_type="camera_preset", target_id=preset_id,
        before=before, after={"name": updated.name, "settings": updated.settings},
    )
    return updated


@router.delete("/presets/{preset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_camera_preset(
    preset_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[StaffPrincipal, Depends(require_permission("cameras:manage"))],
) -> None:
    preset, _camera, store = await _authorize_preset(db, request, principal, preset_id)
    before = {"camera_id": str(preset.camera_id), "name": preset.name}
    await CameraPresetService(db).delete(preset_id)
    await _audit(
        db, request, principal, action="camera_preset.deleted", store=store,
        target_type="camera_preset", target_id=preset_id, before=before,
    )
