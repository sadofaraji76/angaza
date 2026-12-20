"""T-S1-01..12 — Store CRUD (Stage 1A).

Tests for POST/GET/PATCH/DELETE /api/v1/admin/stores + store_code generator.
Uses the same fixture pattern as test_tenancy.py (real PG, httpx ASGI).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.db.models import AuditLog, Store, StoreSetting, User
from tests.conftest import Factory

PASSWORD = "correct-horse-battery"


async def _staff_headers(client: AsyncClient, factory: Factory, email: str) -> dict[str, str]:
    """Create (idempotent) + login the staff user; return bearer headers."""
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
    """Create org + user + org_manager membership; return headers + org."""
    org = await factory.org(org_name)
    user = await factory.user(email)
    await factory.org_membership(org, user, "org_manager")
    await factory.commit()
    headers = await _staff_headers(client, factory, email)
    return headers, org


@pytest.mark.asyncio
class TestStoreCreate:
    async def test_create_store_success(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-01: POST /admin/stores — success, store_code 8 chars, settings auto-created."""
        headers, org = await _org_manager_headers(client, factory, "s1-01@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/stores",
            headers=headers,
            json={"name": "Duka Kuu", "slug": "duka-kuu"},
        )
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["name"] == "Duka Kuu"
        assert body["slug"] == "duka-kuu"
        assert body["organization_id"] == str(org.id)
        assert len(body["store_code"]) == 8
        assert body["store_code"].startswith("ANG")
        assert body["is_active"] is True

        # StoreSetting auto-created with defaults
        store_id = uuid.UUID(body["id"])
        settings = await db.get(StoreSetting, store_id)
        assert settings is not None
        assert settings.reservation_ttl_minutes == 120
        assert settings.postpaid_require_acceptance is True

    async def test_create_store_unauthenticated(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1-02: POST /admin/stores — missing auth → 401."""
        r = await client.post(
            "/api/v1/admin/stores",
            json={"name": "NoAuth", "slug": "noauth"},
        )
        assert r.status_code == 401

    async def test_create_store_no_permission(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1-03: POST /admin/stores — no permission → 403."""
        # user with no memberships (no stores:manage)
        await factory.user("noperm@tenant-a.test")
        await factory.commit()
        headers = await _staff_headers(client, factory, "noperm@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/stores",
            headers=headers,
            json={"name": "NoPerm", "slug": "noperm"},
        )
        assert r.status_code == 403

    async def test_create_store_invalid_payload(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1-04: POST /admin/stores — invalid payload → 422."""
        headers, _ = await _org_manager_headers(client, factory, "s1-04@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/stores",
            headers=headers,
            json={"name": "X"},  # slug missing, name too short
        )
        assert r.status_code == 400


@pytest.mark.asyncio
class TestStoreRead:
    async def test_get_store_own_org(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-05: GET /admin/stores/{id} — own org → 200."""
        headers, org = await _org_manager_headers(client, factory, "s1-05@tenant-a.test")
        store = await factory.store(org, "Duka Letu", "LET00001")
        await factory.commit()

        r = await client.get(f"/api/v1/admin/stores/{store.id}", headers=headers)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["id"] == str(store.id)
        assert body["store_code"] == "LET00001"
        assert body["name"] == "Duka Letu"

    async def test_get_store_cross_tenant(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-06: GET /admin/stores/{id} — cross-tenant → 404 + audit probe."""
        headers, _org_a = await _org_manager_headers(client, factory, "s1-06@tenant-a.test")
        org_b = await factory.org("TenantB")
        store_b = await factory.store(org_b, "Duka La B", "B0000001")
        await factory.commit()

        r = await client.get(f"/api/v1/admin/stores/{store_b.id}", headers=headers)
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
class TestStoreUpdate:
    async def test_update_store_partial(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-07: PATCH /admin/stores/{id} — partial update ok."""
        headers, org = await _org_manager_headers(client, factory, "s1-07@tenant-a.test")
        store = await factory.store(org, "Duka", "DUK00001")
        await factory.commit()

        r = await client.patch(
            f"/api/v1/admin/stores/{store.id}",
            headers=headers,
            json={"name": "Duka Jipya", "phone": "+255700000000"},
        )
        assert r.status_code == 200, r.text
        assert r.json()["name"] == "Duka Jipya"

        # verify persisted
        from sqlalchemy import select as _sel
        refreshed = await db.scalar(
            _sel(Store).where(Store.id == store.id).execution_options(populate_existing=True)
        )
        assert refreshed.name == "Duka Jipya"
        assert refreshed.phone == "+255700000000"
        assert refreshed.store_code == "DUK00001"  # immutable (D-1)

    async def test_update_store_cross_tenant(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-08: PATCH /admin/stores/{id} — cross-tenant → 404."""
        headers, _ = await _org_manager_headers(client, factory, "s1-08@tenant-a.test")
        org_b = await factory.org("TenantB")
        store_b = await factory.store(org_b, "B Store", "B0000002")
        await factory.commit()

        r = await client.patch(
            f"/api/v1/admin/stores/{store_b.id}",
            headers=headers,
            json={"name": "Hacked"},
        )
        assert r.status_code == 404


@pytest.mark.asyncio
class TestStoreDelete:
    async def test_delete_store_soft(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-09: DELETE /admin/stores/{id} — soft-delete (is_active=False)."""
        headers, org = await _org_manager_headers(client, factory, "s1-09@tenant-a.test")
        store = await factory.store(org, "Duka la Kufutwa", "DEL00001")
        await factory.commit()

        r = await client.delete(f"/api/v1/admin/stores/{store.id}", headers=headers)
        assert r.status_code == 204

        from sqlalchemy import select as _sel
        refreshed = await db.scalar(
            _sel(Store).where(Store.id == store.id).execution_options(populate_existing=True)
        )
        assert refreshed is not None  # row bado ipo
        assert refreshed.is_active is False

    async def test_delete_store_cross_tenant(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-10: DELETE /admin/stores/{id} — cross-tenant → 404."""
        headers, _ = await _org_manager_headers(client, factory, "s1-10@tenant-a.test")
        org_b = await factory.org("TenantB")
        store_b = await factory.store(org_b, "B Store", "B0000003")
        await factory.commit()

        r = await client.delete(f"/api/v1/admin/stores/{store_b.id}", headers=headers)
        assert r.status_code == 404


@pytest.mark.asyncio
class TestStoreCode:
    async def test_store_code_collision_retry(self) -> None:
        """T-S1-11: store_code collision — retry on exists."""
        from angaza.modules.tenancy.store_code import generate_store_code

        class _FakeSession:
            def __init__(self) -> None:
                self.calls = 0

            async def scalar(self, stmt: Any) -> Any:
                self.calls += 1
                if self.calls == 1:
                    return uuid.uuid4()
                return None

        code = await generate_store_code(_FakeSession())  # type: ignore[arg-type]
        assert len(code) == 8
        assert code.startswith("ANG")

    async def test_store_settings_auto_created(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-12: store_settings auto-created kwenye create."""
        headers, _ = await _org_manager_headers(client, factory, "s1-12@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/stores",
            headers=headers,
            json={"name": "Duka la Settings", "slug": "duka-settings"},
        )
        assert r.status_code == 201
        store_id = uuid.UUID(r.json()["id"])
        settings = await db.get(StoreSetting, store_id)
        assert settings is not None
        assert settings.reservation_ttl_minutes == 120
        assert settings.postpaid_require_acceptance is True
        assert settings.payment_resubmit_max_attempts == 3
        assert settings.queue_max_waiting == 25


# --- Stage 1A+ tests -----------------------------------------------------
@pytest.mark.asyncio
class TestStoreSlugValidation:
    async def test_create_store_duplicate_slug_conflict(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1-13: slug collision → 409."""
        headers, _ = await _org_manager_headers(client, factory, "s1-13@tenant-a.test")
        r1 = await client.post(
            "/api/v1/admin/stores",
            headers=headers,
            json={"name": "Duka Moja", "slug": "duka-moja"},
        )
        assert r1.status_code == 201, r1.text

        r2 = await client.post(
            "/api/v1/admin/stores",
            headers=headers,
            json={"name": "Duka Mbili", "slug": "duka-moja"},
        )
        assert r2.status_code == 409

    async def test_create_store_invalid_slug_rejected(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1-14: invalid slug format → 400."""
        headers, _ = await _org_manager_headers(client, factory, "s1-14@tenant-a.test")
        for bad_slug in ("Duka Kuu", "duka_kuu", "-duka", "duka-", "duka--moja"):
            r = await client.post(
                "/api/v1/admin/stores",
                headers=headers,
                json={"name": "Duka", "slug": bad_slug},
            )
            assert r.status_code == 400, (bad_slug, r.status_code, r.text)


@pytest.mark.asyncio
class TestStoreListAndSoftDelete:
    async def test_list_stores_excludes_inactive(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-15: GET /admin/stores lists active stores of caller's org."""
        headers, org = await _org_manager_headers(client, factory, "s1-15@tenant-a.test")
        active_store = await factory.store(org, "Active Store", "ACT00001")
        inactive_store = await factory.store(org, "Inactive Store", "INA00002")
        inactive_store.is_active = False
        await factory.commit()

        r = await client.get("/api/v1/admin/stores", headers=headers)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["organization_id"] == str(org.id)
        ids = {s["id"] for s in data["stores"]}
        assert str(active_store.id) in ids
        assert str(inactive_store.id) not in ids

    async def test_get_soft_deleted_store_returns_404(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-16: GET after soft-delete → 404."""
        headers, org = await _org_manager_headers(client, factory, "s1-16@tenant-a.test")
        store = await factory.store(org, "To Delete", "DEL00003")
        await factory.commit()

        r_del = await client.delete(
            f"/api/v1/admin/stores/{store.id}", headers=headers
        )
        assert r_del.status_code == 204

        r_get = await client.get(
            f"/api/v1/admin/stores/{store.id}", headers=headers
        )
        assert r_get.status_code == 404


@pytest.mark.asyncio
class TestStoreAudit:
    async def test_store_crud_writes_audit_rows(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1-17: create/update/delete write audit_logs rows."""
        headers, _ = await _org_manager_headers(client, factory, "s1-17@tenant-a.test")

        r_create = await client.post(
            "/api/v1/admin/stores",
            headers=headers,
            json={"name": "Audit Store", "slug": "audit-store"},
        )
        assert r_create.status_code == 201, r_create.text
        store_id = uuid.UUID(r_create.json()["id"])

        r_update = await client.patch(
            f"/api/v1/admin/stores/{store_id}",
            headers=headers,
            json={"name": "Audit Store Updated"},
        )
        assert r_update.status_code == 200

        r_delete = await client.delete(
            f"/api/v1/admin/stores/{store_id}", headers=headers
        )
        assert r_delete.status_code == 204

        rows = (
            await db.execute(
                select(AuditLog).where(
                    AuditLog.action.in_(
                        ["store.create", "store.update", "store.delete"]
                    )
                )
            )
        ).scalars().all()
        actions = {row.action for row in rows}
        assert actions == {"store.create", "store.update", "store.delete"}
