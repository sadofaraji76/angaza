"""T-RES-01..05 — stock reservation primitives (Stage 2, Phase 2)."""

from __future__ import annotations

import asyncio

import pytest

from angaza.core.errors import ConflictError
from angaza.db.engine import get_sessionmaker
from angaza.db.models import Inventory, StockReservation
from angaza.modules.catalog.inventory_service import InventoryService
from tests.conftest import Factory


@pytest.mark.asyncio
class TestReserveConcurrency:
    async def test_res_01_concurrency(self, factory: Factory) -> None:
        """T-RES-01: 20 parallel reserves for last 10 units ⇒ exactly 10 succeed."""
        org = await factory.org("TenantA")
        store = await factory.store(org, "Res Store", "RES00001")
        prod = await factory.product(store, "RES-SKU-1")
        await factory.inventory(prod, quantity_on_hand=10)
        await factory.commit()

        maker = get_sessionmaker()
        product_id = prod.id
        store_id = store.id

        async def attempt() -> str:
            async with maker() as session:
                svc = InventoryService(session)
                try:
                    await svc.reserve(product_id, store_id, 1, ttl_minutes=5)
                    await session.commit()
                    return "ok"
                except ConflictError:
                    await session.rollback()
                    return "conflict"

        results = await asyncio.gather(*[attempt() for _ in range(20)])
        assert results.count("ok") == 10
        assert results.count("conflict") == 10


@pytest.mark.asyncio
class TestReleaseAndCommit:
    async def test_res_02_release(self, factory: Factory) -> None:
        """T-RES-02: release → qty_reserved decreases, status released."""
        org = await factory.org("TenantA")
        store = await factory.store(org, "Rel Store", "RES00002")
        prod = await factory.product(store, "RES-SKU-2")
        await factory.inventory(prod, quantity_on_hand=10)
        await factory.commit()

        maker = get_sessionmaker()
        async with maker() as session:
            svc = InventoryService(session)
            res = await svc.reserve(prod.id, store.id, 3, ttl_minutes=5)
            await session.commit()
            rid = res.id

        async with maker() as session:
            svc = InventoryService(session)
            released = await svc.release(rid)
            await session.commit()
            assert released.status == "released"

        async with maker() as session:
            inv = await session.get(Inventory, prod.id)
            assert inv is not None
            assert inv.quantity_reserved == 0
            assert inv.quantity_on_hand == 10

    async def test_res_03_commit(self, factory: Factory) -> None:
        """T-RES-03: commit → qty_on_hand decreases; qty_reserved decreases."""
        org = await factory.org("TenantA")
        store = await factory.store(org, "Com Store", "RES00003")
        prod = await factory.product(store, "RES-SKU-3")
        await factory.inventory(prod, quantity_on_hand=10)
        await factory.commit()

        maker = get_sessionmaker()
        async with maker() as session:
            svc = InventoryService(session)
            res = await svc.reserve(prod.id, store.id, 2, ttl_minutes=5)
            await session.commit()
            rid = res.id

        async with maker() as session:
            svc = InventoryService(session)
            committed = await svc.commit(rid)
            await session.commit()
            assert committed.status == "committed"

        async with maker() as session:
            inv = await session.get(Inventory, prod.id)
            assert inv is not None
            assert inv.quantity_on_hand == 8
            assert inv.quantity_reserved == 0


@pytest.mark.asyncio
class TestExpireSweep:
    async def test_res_04_expire_sweep(self, factory: Factory) -> None:
        """T-RES-04: expire sweep marks expired, releases reserved qty."""
        org = await factory.org("TenantA")
        store = await factory.store(org, "Exp Store", "RES00004")
        prod = await factory.product(store, "RES-SKU-4")
        await factory.inventory(prod, quantity_on_hand=10)
        await factory.commit()

        maker = get_sessionmaker()
        async with maker() as session:
            svc = InventoryService(session)
            res = await svc.reserve(prod.id, store.id, 3, ttl_minutes=-1)
            await session.commit()
            rid = res.id

        async with maker() as session:
            svc = InventoryService(session)
            count = await svc.expire_sweep()
            await session.commit()
            assert count >= 1

        async with maker() as session:
            res2 = await session.get(StockReservation, rid)
            assert res2 is not None
            assert res2.status == "expired"
            inv = await session.get(Inventory, prod.id)
            assert inv is not None
            assert inv.quantity_reserved == 0


@pytest.mark.asyncio
class TestInsufficientStock:
    async def test_res_05_insufficient_stock(self, factory: Factory) -> None:
        """T-RES-05: reserve more than available → ConflictError INSUFFICIENT_STOCK."""
        org = await factory.org("TenantA")
        store = await factory.store(org, "Ins Store", "RES00005")
        prod = await factory.product(store, "RES-SKU-5")
        await factory.inventory(prod, quantity_on_hand=3)
        await factory.commit()

        maker = get_sessionmaker()
        async with maker() as session:
            svc = InventoryService(session)
            with pytest.raises(ConflictError) as exc:
                await svc.reserve(prod.id, store.id, 5)
            assert exc.value.code == "INSUFFICIENT_STOCK"
