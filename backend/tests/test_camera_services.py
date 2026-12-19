from __future__ import annotations

import uuid

import pytest

from angaza.core.errors import NotFoundError
from angaza.modules.cameras.schemas import (
    CameraCreate,
    CameraPresetCreate,
    CameraPresetUpdate,
    CameraUpdate,
)
from angaza.modules.cameras.service import CameraPresetService, CameraService

pytestmark = pytest.mark.asyncio


async def setup_store(factory):
    org = await factory.org(f"CameraOrg-{uuid.uuid4().hex[:6]}")
    return await factory.store(
        org, "Camera Store", uuid.uuid4().hex[:3].upper()
    )


async def setup_camera(db, factory):
    store = await setup_store(factory)
    camera = await CameraService(db).create(
        store.id,
        CameraCreate(name="Front Camera"),
    )
    return store, camera


async def test_camera_create(db, factory):
    store = await setup_store(factory)
    camera = await CameraService(db).create(
        store.id, CameraCreate(name="Front Camera")
    )
    assert camera.store_id == store.id
    assert camera.name == "Front Camera"


async def test_camera_create_defaults_to_simulated(db, factory):
    store = await setup_store(factory)
    camera = await CameraService(db).create(
        store.id, CameraCreate(name="Camera A")
    )
    assert camera.provider_type == "simulated"


async def test_camera_list_for_store(db, factory):
    store = await setup_store(factory)
    service = CameraService(db)
    await service.create(store.id, CameraCreate(name="Camera A"))
    await service.create(store.id, CameraCreate(name="Camera B"))
    cameras = await service.list_for_store(store.id)
    assert len(cameras) == 2


async def test_camera_list_does_not_mix_stores(db, factory):
    store_a = await setup_store(factory)
    store_b = await setup_store(factory)
    service = CameraService(db)
    await service.create(store_a.id, CameraCreate(name="Camera A"))
    await service.create(store_b.id, CameraCreate(name="Camera B"))
    cameras = await service.list_for_store(store_a.id)
    assert len(cameras) == 1
    assert cameras[0].name == "Camera A"


async def test_camera_get(db, factory):
    _, camera = await setup_camera(db, factory)
    result = await CameraService(db).get(camera.id)
    assert result.id == camera.id


async def test_camera_update_name(db, factory):
    _, camera = await setup_camera(db, factory)
    updated = await CameraService(db).update(
        camera.id, CameraUpdate(name="Updated Camera")
    )
    assert updated.name == "Updated Camera"


async def test_camera_update_metadata(db, factory):
    _, camera = await setup_camera(db, factory)
    updated = await CameraService(db).update(
        camera.id, CameraUpdate(camera_metadata={"zone": "entrance"})
    )
    assert updated.camera_metadata == {"zone": "entrance"}


async def test_camera_update_empty_payload(db, factory):
    _, camera = await setup_camera(db, factory)
    updated = await CameraService(db).update(camera.id, CameraUpdate())
    assert updated.id == camera.id


async def test_camera_delete(db, factory):
    _, camera = await setup_camera(db, factory)
    service = CameraService(db)
    await service.delete(camera.id)
    with pytest.raises(NotFoundError):
        await service.get(camera.id)


async def test_camera_duplicate_name_is_rejected(db, factory):
    from angaza.core.errors import ConflictError

    store = await setup_store(factory)
    service = CameraService(db)
    await service.create(store.id, CameraCreate(name="Duplicate"))
    with pytest.raises(ConflictError):
        await service.create(store.id, CameraCreate(name="Duplicate"))


async def test_same_camera_name_allowed_in_different_stores(db, factory):
    store_a = await setup_store(factory)
    store_b = await setup_store(factory)
    service = CameraService(db)
    a = await service.create(store_a.id, CameraCreate(name="Front"))
    b = await service.create(store_b.id, CameraCreate(name="Front"))
    assert a.id != b.id


async def test_preset_create(db, factory):
    _, camera = await setup_camera(db, factory)
    preset = await CameraPresetService(db).create(
        camera.id,
        CameraPresetCreate(name="Entrance", settings={"pan": 10}),
    )
    assert preset.camera_id == camera.id
    assert preset.name == "Entrance"


async def test_preset_list(db, factory):
    _, camera = await setup_camera(db, factory)
    service = CameraPresetService(db)
    await service.create(camera.id, CameraPresetCreate(name="Preset A"))
    await service.create(camera.id, CameraPresetCreate(name="Preset B"))
    presets = await service.list_for_camera(camera.id)
    assert len(presets) == 2


async def test_preset_get(db, factory):
    _, camera = await setup_camera(db, factory)
    service = CameraPresetService(db)
    preset = await service.create(
        camera.id, CameraPresetCreate(name="Entrance")
    )
    result = await service.get(preset.id)
    assert result.id == preset.id


async def test_preset_update(db, factory):
    _, camera = await setup_camera(db, factory)
    service = CameraPresetService(db)
    preset = await service.create(
        camera.id, CameraPresetCreate(name="Old Name")
    )
    updated = await service.update(
        preset.id,
        CameraPresetUpdate(name="New Name", settings={"zoom": 2}),
    )
    assert updated.name == "New Name"
    assert updated.settings == {"zoom": 2}


async def test_preset_delete(db, factory):
    _, camera = await setup_camera(db, factory)
    service = CameraPresetService(db)
    preset = await service.create(
        camera.id, CameraPresetCreate(name="To Delete")
    )
    await service.delete(preset.id)
    with pytest.raises(NotFoundError):
        await service.get(preset.id)


async def test_duplicate_preset_name_is_rejected(db, factory):
    from angaza.core.errors import ConflictError

    _, camera = await setup_camera(db, factory)
    service = CameraPresetService(db)
    await service.create(camera.id, CameraPresetCreate(name="Duplicate"))
    with pytest.raises(ConflictError):
        await service.create(
            camera.id, CameraPresetCreate(name="Duplicate")
        )


async def test_same_preset_name_allowed_on_different_cameras(db, factory):
    store = await setup_store(factory)
    camera_service = CameraService(db)
    camera_a = await camera_service.create(
        store.id, CameraCreate(name="Camera A")
    )
    camera_b = await camera_service.create(
        store.id, CameraCreate(name="Camera B")
    )
    service = CameraPresetService(db)
    a = await service.create(
        camera_a.id, CameraPresetCreate(name="Entrance")
    )
    b = await service.create(
        camera_b.id, CameraPresetCreate(name="Entrance")
    )
    assert a.id != b.id
