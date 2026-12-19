from __future__ import annotations

import uuid

import pytest


async def authenticated_admin(client, factory):
    user = await factory.user(
        f"camera-admin-{uuid.uuid4().hex[:8]}@test.local"
    )
    user.is_platform_admin = True
    await factory.commit()

    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": user.email,
            "password": "correct-horse-battery",
        },
    )
    assert response.status_code == 200
    return {
        "Authorization": f"Bearer {response.json()['access_token']}"
    }


@pytest.mark.asyncio
async def test_camera_routes_full_lifecycle(client, factory):
    org = await factory.org("Camera Routes Org")
    store = await factory.store(
        org, "Camera Routes Store", uuid.uuid4().hex[:3].upper()
    )
    headers = await authenticated_admin(client, factory)

    created = await client.post(
        f"/api/v1/admin/stores/{store.id}/cameras",
        headers=headers,
        json={
            "name": "Front Entrance",
            "provider_type": "simulated",
            "camera_metadata": {"zone": "front"},
        },
    )
    assert created.status_code == 201
    camera = created.json()
    camera_id = camera["id"]

    listed = await client.get(
        f"/api/v1/admin/stores/{store.id}/cameras",
        headers=headers,
    )
    assert listed.status_code == 200
    assert len(listed.json()["cameras"]) == 1

    updated = await client.patch(
        f"/api/v1/admin/cameras/{camera_id}",
        headers=headers,
        json={
            "name": "Updated Entrance",
            "camera_metadata": {"zone": "main entrance"},
        },
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated Entrance"

    tested = await client.post(
        f"/api/v1/admin/cameras/{camera_id}/test",
        headers=headers,
    )
    assert tested.status_code == 200
    assert tested.json()["camera_id"] == camera_id

    preset_created = await client.post(
        f"/api/v1/admin/cameras/{camera_id}/presets",
        headers=headers,
        json={
            "name": "Entrance View",
            "description": "Main entrance view",
            "settings": {"pan": 10, "tilt": 5},
        },
    )
    assert preset_created.status_code == 201
    preset_id = preset_created.json()["id"]

    preset_list = await client.get(
        f"/api/v1/admin/cameras/{camera_id}/presets",
        headers=headers,
    )
    assert preset_list.status_code == 200
    assert len(preset_list.json()["presets"]) == 1

    preset_updated = await client.patch(
        f"/api/v1/admin/presets/{preset_id}",
        headers=headers,
        json={
            "name": "Updated View",
            "settings": {"zoom": 2},
        },
    )
    assert preset_updated.status_code == 200
    assert preset_updated.json()["name"] == "Updated View"

    preset_deleted = await client.delete(
        f"/api/v1/admin/presets/{preset_id}",
        headers=headers,
    )
    assert preset_deleted.status_code == 204

    camera_deleted = await client.delete(
        f"/api/v1/admin/cameras/{camera_id}",
        headers=headers,
    )
    assert camera_deleted.status_code == 204


@pytest.mark.asyncio
async def test_camera_hardware_provider_not_configured_returns_503(
    client, factory
):
    org = await factory.org("Hardware Camera Org")
    store = await factory.store(
        org, "Hardware Camera Store", uuid.uuid4().hex[:3].upper()
    )
    headers = await authenticated_admin(client, factory)

    created = await client.post(
        f"/api/v1/admin/stores/{store.id}/cameras",
        headers=headers,
        json={"name": "Hardware Camera", "provider_type": "hardware"},
    )
    assert created.status_code == 201

    response = await client.post(
        f"/api/v1/admin/cameras/{created.json()['id']}/test",
        headers=headers,
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == (
        "CAMERA_PROVIDER_NOT_CONFIGURED"
    )


@pytest.mark.asyncio
async def test_camera_routes_require_authentication(client, factory):
    org = await factory.org("Unauth Camera Org")
    store = await factory.store(
        org, "Unauth Camera Store", uuid.uuid4().hex[:3].upper()
    )

    response = await client.get(
        f"/api/v1/admin/stores/{store.id}/cameras"
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_camera_store_not_found(client, factory):
    headers = await authenticated_admin(client, factory)
    response = await client.get(
        f"/api/v1/admin/stores/{uuid.uuid4()}/cameras",
        headers=headers,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_camera_get_unknown_camera_returns_not_found(
    client, factory
):
    headers = await authenticated_admin(client, factory)
    response = await client.patch(
        f"/api/v1/admin/cameras/{uuid.uuid4()}",
        headers=headers,
        json={"name": "Missing"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_camera_presets_unknown_camera_returns_not_found(
    client, factory
):
    headers = await authenticated_admin(client, factory)
    response = await client.get(
        f"/api/v1/admin/cameras/{uuid.uuid4()}/presets",
        headers=headers,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_camera_preset_unknown_id_returns_not_found(
    client, factory
):
    headers = await authenticated_admin(client, factory)
    response = await client.patch(
        f"/api/v1/admin/presets/{uuid.uuid4()}",
        headers=headers,
        json={"name": "Missing preset"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_camera_create_rejects_invalid_payload(client, factory):
    org = await factory.org("Invalid Camera Org")
    store = await factory.store(
        org, "Invalid Camera Store", uuid.uuid4().hex[:3].upper()
    )
    headers = await authenticated_admin(client, factory)

    response = await client.post(
        f"/api/v1/admin/stores/{store.id}/cameras",
        headers=headers,
        json={"name": "   ", "provider_type": "simulated"},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_camera_list_is_empty_for_new_store(client, factory):
    org = await factory.org("Empty Camera Org")
    store = await factory.store(
        org, "Empty Camera Store", uuid.uuid4().hex[:3].upper()
    )
    headers = await authenticated_admin(client, factory)

    response = await client.get(
        f"/api/v1/admin/stores/{store.id}/cameras",
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["cameras"] == []
