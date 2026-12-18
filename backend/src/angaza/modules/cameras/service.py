from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from angaza.core.errors import ConflictError, NotFoundError
from angaza.db.models import Store
from .models import Camera, CameraPreset
from .schemas import (
    CameraCreate,
    CameraPresetCreate,
    CameraPresetUpdate,
    CameraUpdate,
)


def _is_named_unique_violation(exc: IntegrityError, constraint: str) -> bool:
    """Find the exact PostgreSQL unique constraint through wrapped DBAPI errors."""
    pending = [exc]
    seen: set[int] = set()

    while pending:
        current = pending.pop()
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))

        sqlstate = (
            getattr(current, "sqlstate", None)
            or getattr(current, "pgcode", None)
        )
        constraint_name = getattr(current, "constraint_name", None)

        diag = getattr(current, "diag", None)
        if diag is not None:
            constraint_name = (
                constraint_name
                or getattr(diag, "constraint_name", None)
            )

        if sqlstate == "23505" and constraint_name == constraint:
            return True

        for attr in ("orig", "__cause__", "__context__"):
            nested = getattr(current, attr, None)
            if nested is not None:
                pending.append(nested)

    return False


async def _commit_or_conflict(
    db: AsyncSession, *, constraint: str, code: str, message: str
) -> None:
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        if _is_named_unique_violation(exc, constraint):
            raise ConflictError(code, message) from exc
        raise


class CameraService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, camera_id: uuid.UUID) -> Camera:
        camera = await self.db.get(Camera, camera_id)
        if camera is None:
            raise NotFoundError()
        return camera

    async def list_for_store(self, store_id: uuid.UUID) -> list[Camera]:
        result = await self.db.execute(
            select(Camera)
            .where(Camera.store_id == store_id)
            .order_by(Camera.created_at.desc())
        )
        return list(result.scalars().all())

    async def create(self, store_id: uuid.UUID, body: CameraCreate) -> Camera:
        if await self.db.get(Store, store_id) is None:
            raise NotFoundError()
        camera = Camera(
            id=uuid.uuid4(),
            store_id=store_id,
            name=body.name,
            provider_type=body.provider_type,
            status="offline",
            camera_metadata=body.camera_metadata,
        )
        self.db.add(camera)
        await _commit_or_conflict(
            self.db,
            constraint="uq_camera_store_name",
            code="CAMERA_NAME_EXISTS",
            message="A camera with this name already exists in this store.",
        )
        await self.db.refresh(camera)
        return camera

    async def update(self, camera_id: uuid.UUID, body: CameraUpdate) -> Camera:
        camera = await self.get(camera_id)
        changes = body.model_dump(exclude_unset=True)
        for key, value in changes.items():
            setattr(camera, key, value)
        if changes:
            await _commit_or_conflict(
                self.db,
                constraint="uq_camera_store_name",
                code="CAMERA_NAME_EXISTS",
                message="A camera with this name already exists in this store.",
            )
            await self.db.refresh(camera)
        return camera

    async def delete(self, camera_id: uuid.UUID) -> Camera:
        camera = await self.get(camera_id)
        await self.db.delete(camera)
        await self.db.flush()
        return camera


class CameraPresetService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, preset_id: uuid.UUID) -> CameraPreset:
        preset = await self.db.get(CameraPreset, preset_id)
        if preset is None:
            raise NotFoundError()
        return preset

    async def list_for_camera(self, camera_id: uuid.UUID) -> list[CameraPreset]:
        result = await self.db.execute(
            select(CameraPreset)
            .where(CameraPreset.camera_id == camera_id)
            .order_by(CameraPreset.created_at.desc())
        )
        return list(result.scalars().all())

    async def create(
        self, camera_id: uuid.UUID, body: CameraPresetCreate
    ) -> CameraPreset:
        if await self.db.get(Camera, camera_id) is None:
            raise NotFoundError()
        preset = CameraPreset(
            id=uuid.uuid4(),
            camera_id=camera_id,
            name=body.name,
            description=body.description,
            settings=body.settings,
        )
        self.db.add(preset)
        await _commit_or_conflict(
            self.db,
            constraint="uq_camera_preset_camera_name",
            code="CAMERA_PRESET_NAME_EXISTS",
            message="A preset with this name already exists for this camera.",
        )
        await self.db.refresh(preset)
        return preset

    async def update(
        self, preset_id: uuid.UUID, body: CameraPresetUpdate
    ) -> CameraPreset:
        preset = await self.get(preset_id)
        changes = body.model_dump(exclude_unset=True)
        for key, value in changes.items():
            setattr(preset, key, value)
        if changes:
            await _commit_or_conflict(
                self.db,
                constraint="uq_camera_preset_camera_name",
                code="CAMERA_PRESET_NAME_EXISTS",
                message="A preset with this name already exists for this camera.",
            )
            await self.db.refresh(preset)
        return preset

    async def delete(self, preset_id: uuid.UUID) -> CameraPreset:
        preset = await self.get(preset_id)
        await self.db.delete(preset)
        await self.db.flush()
        return preset
