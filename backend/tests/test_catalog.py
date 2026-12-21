"""T-CAT-01..04 — catalog, category, inventory adjust, live-pinnable (Stage 2)."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.db.models import InventoryAdjustment, User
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


async def _store_admin(
    client: AsyncClient, factory: Factory, email: str, store_code: str | None = None
):
    org = await factory.org("TenantA")
    code = store_code or f"CAT{uuid.uuid4().hex[:5].upper()}"
    store = await factory.store(org, "Catalog Store", code)
    user = await factory.user(email)
    await factory.store_membership(store, user, "store_admin")
    await factory.commit()
    headers = await _staff_headers(client, factory, email)
    return headers, store


@pytest.mark.asyncio
class TestProductCRUD:
    async def test_create_list_update_delete(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-CAT-01: product CRUD — create, list, update, soft-delete."""
        headers, store = await _store_admin(client, factory, "cat01@tenant-a.test")

        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/products",
            headers=headers,
            json={
                "sku": "OIL-001",
                "name_sw": "Mafuta ya Kupikia",
                "name_en": "Cooking Oil",
                "price_cents": 500000,
                "initial_quantity": 10,
            },
        )
        assert r.status_code == 201, r.text
        pid = r.json()["id"]

        rl = await client.get(
            f"/api/v1/admin/stores/{store.id}/products", headers=headers
        )
        assert rl.status_code == 200
        assert any(p["sku"] == "OIL-001" for p in rl.json()["products"])

        ru = await client.patch(
            f"/api/v1/admin/stores/{store.id}/products/{pid}",
            headers=headers,
            json={"price_cents": 550000},
        )
        assert ru.status_code == 200
        assert ru.json()["price_cents"] == 550000

        rd = await client.delete(
            f"/api/v1/admin/stores/{store.id}/products/{pid}", headers=headers
        )
        assert rd.status_code == 204

        rl2 = await client.get(
            f"/api/v1/admin/stores/{store.id}/products", headers=headers
        )
        assert all(p["id"] != pid for p in rl2.json()["products"])


@pytest.mark.asyncio
class TestCategoryDepth:
    async def test_depth_limit_2(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-CAT-02: category CRUD; depth > 2 rejected."""
        headers, store = await _store_admin(client, factory, "cat02@tenant-a.test")

        r1 = await client.post(
            f"/api/v1/admin/stores/{store.id}/categories",
            headers=headers,
            json={"name_sw": "Vinywaji", "name_en": "Drinks"},
        )
        assert r1.status_code == 201
        root_id = r1.json()["id"]

        r2 = await client.post(
            f"/api/v1/admin/stores/{store.id}/categories",
            headers=headers,
            json={"name_sw": "Soda", "name_en": "Soda", "parent_id": root_id},
        )
        assert r2.status_code == 201
        child_id = r2.json()["id"]

        r3 = await client.post(
            f"/api/v1/admin/stores/{store.id}/categories",
            headers=headers,
            json={"name_sw": "Coke", "name_en": "Coke", "parent_id": child_id},
        )
        assert r3.status_code == 409


@pytest.mark.asyncio
class TestInventoryAdjust:
    async def test_adjust_creates_ledger(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-CAT-03: PATCH inventory creates ledger row."""
        headers, store = await _store_admin(client, factory, "cat03@tenant-a.test")
        prod = await factory.product(store, "INV-ADJ-001")
        await factory.inventory(prod, quantity_on_hand=5)
        await factory.commit()

        r = await client.patch(
            f"/api/v1/admin/stores/{store.id}/inventory/{prod.id}",
            headers=headers,
            json={"delta": 10, "reason": "restock"},
        )
        assert r.status_code == 200, r.text
        assert r.json()["quantity_on_hand"] == 15

        rows = (
            await db.scalars(
                select(InventoryAdjustment).where(
                    InventoryAdjustment.product_id == prod.id
                )
            )
        ).all()
        assert len(rows) == 1
        assert rows[0].delta == 10
        assert rows[0].quantity_after == 15


@pytest.mark.asyncio
class TestLivePinnable:
    async def test_flag_persists(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-CAT-04: live-pinnable flag persists; default true."""
        headers, store = await _store_admin(client, factory, "cat04@tenant-a.test")
        r1 = await client.post(
            f"/api/v1/admin/stores/{store.id}/products",
            headers=headers,
            json={
                "sku": "LIVE-1",
                "name_sw": "B1",
                "name_en": "P1",
                "price_cents": 100,
            },
        )
        assert r1.status_code == 201
        assert r1.json()["is_live_pinnable"] is True

        r2 = await client.post(
            f"/api/v1/admin/stores/{store.id}/products",
            headers=headers,
            json={
                "sku": "LIVE-2",
                "name_sw": "B2",
                "name_en": "P2",
                "price_cents": 100,
                "is_live_pinnable": False,
            },
        )
        assert r2.status_code == 201
        assert r2.json()["is_live_pinnable"] is False
