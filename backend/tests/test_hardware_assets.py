"""T-HW-01..10 — Hardware asset CRUD (Stage 2 preview)."""

from __future__ import annotations

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.db.models import AuditLog, User
from tests.conftest import Factory

PASSWORD = "correct-horse-battery"


async def _staff_headers(client: AsyncClient, factory: Factory, email: str) -> dict[str, str]:
    existing = (
        await factory.session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if existing is None:
        await factory.user(email)
    await factory.commit()
    r = await client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def _org_manager_headers(
    client: AsyncClient, factory: Factory, email: str, org_name: str = "TenantA"
):
    org = await factory.org(org_name)
    user = await factory.user(email)
    await factory.org_membership(org, user, "org_manager")
    await factory.commit()
    headers = await _staff_headers(client, factory, email)
    return headers, org


def _create_payload(serial: str = "CAM-0001", model: str = "PTZ-X1", mfr: str = "PartnerCo"):
    return {
        "serial_number": serial,
        "model": model,
        "manufacturer": mfr,
        "currency": "TZS",
    }


@pytest.mark.asyncio
class TestHardwareAssetCreate:
    async def test_create_asset_in_stock(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-HW-01: create asset → status in_stock, audit row written."""
        headers, _org = await _org_manager_headers(client, factory, "hw01@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-01-0001"),
        )
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["status"] == "in_stock"
        assert body["serial_number"] == "CAM-01-0001"
        assert body["store_id"] is None

        audit_rows = (
            await db.execute(
                select(AuditLog).where(AuditLog.action == "hardware_asset.create")
            )
        ).scalars().all()
        assert len(audit_rows) >= 1

    async def test_create_asset_duplicate_serial(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        headers, _ = await _org_manager_headers(client, factory, "hw01b@tenant-a.test")
        r1 = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-DUP-0001"),
        )
        assert r1.status_code == 201
        r2 = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-DUP-0001"),
        )
        assert r2.status_code == 409


@pytest.mark.asyncio
class TestHardwareAssetList:
    async def test_list_org_scoped(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-HW-02: list is org-scoped for org_manager."""
        headers_a, org_a = await _org_manager_headers(client, factory, "hw02a@tenant-a.test")
        headers_b, org_b = await _org_manager_headers(
            client, factory, "hw02b@tenant-b.test", "TenantB"
        )
        store_a = await factory.store(org_a, "Store A", "HWA00001")
        store_b = await factory.store(org_b, "Store B", "HWB00001")
        await factory.commit()

        r1 = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers_a,
            json=_create_payload("CAM-A-0001"),
        )
        assert r1.status_code == 201
        asset_a_id = r1.json()["id"]

        # deploy asset A to store A
        rd = await client.post(
            f"/api/v1/admin/hardware-assets/{asset_a_id}/deploy",
            headers=headers_a,
            json={"store_id": str(store_a.id)},
        )
        assert rd.status_code == 200, rd.text

        # org B lists — must NOT see asset A
        list_b = await client.get("/api/v1/admin/hardware-assets", headers=headers_b)
        assert list_b.status_code == 200
        assert all(a["serial_number"] != "CAM-A-0001" for a in list_b.json()["assets"])

        # org A lists — must see asset A
        list_a = await client.get("/api/v1/admin/hardware-assets", headers=headers_a)
        assert list_a.status_code == 200
        assert any(a["serial_number"] == "CAM-A-0001" for a in list_a.json()["assets"])


@pytest.mark.asyncio
class TestHardwareAssetLifecycle:
    async def test_deploy_asset(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-HW-03: deploy → status transitions, store_id set."""
        headers, org = await _org_manager_headers(client, factory, "hw03@tenant-a.test")
        store = await factory.store(org, "Deploy Store", "HWD00001")
        await factory.commit()

        r = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-D-0001"),
        )
        asset_id = r.json()["id"]
        rd = await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/deploy",
            headers=headers,
            json={"store_id": str(store.id)},
        )
        assert rd.status_code == 200, rd.text
        assert rd.json()["status"] == "deployed"
        assert rd.json()["store_id"] == str(store.id)

    async def test_return_asset(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-HW-05: return → status returned, store_id cleared."""
        headers, org = await _org_manager_headers(client, factory, "hw05@tenant-a.test")
        store = await factory.store(org, "Return Store", "HWR00001")
        await factory.commit()

        r = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-R-0001"),
        )
        asset_id = r.json()["id"]
        await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/deploy",
            headers=headers,
            json={"store_id": str(store.id)},
        )
        rr = await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/return",
            headers=headers,
        )
        assert rr.status_code == 200, rr.text
        assert rr.json()["status"] == "returned"
        assert rr.json()["store_id"] is None

    async def test_retire_requires_prior_state(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-HW-06: retire works from in_stock / returned; fails from deployed."""
        headers, org = await _org_manager_headers(client, factory, "hw06@tenant-a.test")
        store = await factory.store(org, "Retire Store", "HWR00002")
        await factory.commit()

        r = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-RET-0001"),
        )
        asset_id = r.json()["id"]

        # deployed → retire should fail
        await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/deploy",
            headers=headers,
            json={"store_id": str(store.id)},
        )
        r_bad = await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/retire",
            headers=headers,
        )
        assert r_bad.status_code == 409

        # return → retire should succeed
        await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/return", headers=headers
        )
        r_ok = await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/retire", headers=headers
        )
        assert r_ok.status_code == 200, r_ok.text
        assert r_ok.json()["status"] == "retired"


@pytest.mark.asyncio
class TestHardwareAssetCrossTenant:
    async def test_get_asset_cross_tenant_returns_404(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-HW-07: cross-tenant GET → 404 + audit probe."""
        headers_a, org_a = await _org_manager_headers(client, factory, "hw07a@tenant-a.test")
        headers_b, org_b = await _org_manager_headers(
            client, factory, "hw07b@tenant-b.test", "TenantB"
        )
        store_b = await factory.store(org_b, "Store B", "HWT00001")
        await factory.commit()

        r = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers_b,
            json=_create_payload("CAM-B-0001"),
        )
        asset_id = r.json()["id"]
        # deploy to B's store so it's scoped to B
        await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/deploy",
            headers=headers_b,
            json={"store_id": str(store_b.id)},
        )

        # A cannot GET it → 404
        rg = await client.get(
            f"/api/v1/admin/hardware-assets/{asset_id}", headers=headers_a
        )
        assert rg.status_code == 404


@pytest.mark.asyncio
class TestHardwareAssetPermissions:
    async def test_no_permission_403(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-HW-08: user without hardware:manage → 403."""
        await factory.user("noperm-hw@tenant-a.test")
        await factory.commit()
        headers = await _staff_headers(client, factory, "noperm-hw@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-NOPERM-0001"),
        )
        assert r.status_code == 403


@pytest.mark.asyncio
class TestHardwareAssetTransitions:
    async def test_invalid_transition_conflict(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-HW-09: invalid transition → 409 HARDWARE_INVALID_TRANSITION."""
        headers, org = await _org_manager_headers(client, factory, "hw09@tenant-a.test")
        store = await factory.store(org, "T Store", "HWI00001")
        await factory.commit()

        r = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-I-0001"),
        )
        asset_id = r.json()["id"]

        # return from in_stock → 409
        rr = await client.post(
            f"/api/v1/admin/hardware-assets/{asset_id}/return", headers=headers
        )
        assert rr.status_code == 409
        assert rr.json()["error"]["code"] == "HARDWARE_INVALID_TRANSITION"


@pytest.mark.asyncio
class TestHardwareAssetFinancing:
    async def test_financing_fields_persisted(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-HW-10: financing fields persisted + readable."""
        headers, org = await _org_manager_headers(client, factory, "hw10@tenant-a.test")
        store = await factory.store(org, "Finance Store", "HWF00001")
        await factory.commit()

        r = await client.post(
            "/api/v1/admin/hardware-assets",
            headers=headers,
            json=_create_payload("CAM-F-0001"),
        )
        asset_id = r.json()["id"]

        rp = await client.patch(
            f"/api/v1/admin/hardware-assets/{asset_id}",
            headers=headers,
            json={
                "financed_to_store_id": str(store.id),
                "financed_amount_cents": 500000,
                "financing_terms": {"tenor_months": 6, "rate_pct": 3.5},
            },
        )
        assert rp.status_code == 200, rp.text
        body = rp.json()
        assert body["financed_to_store_id"] == str(store.id)
        assert body["financed_amount_cents"] == 500000
        assert body["financing_terms"]["tenor_months"] == 6
