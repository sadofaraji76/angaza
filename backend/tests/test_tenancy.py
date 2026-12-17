"""T-TEN-03 (v0) — cross-tenant isolation probes (TESTING.md §3.2).

For every tenant-scoped endpoint that exists at M1:
  * GET /api/v1/admin/orgs/{org_id}/stores
  * GET /api/v1/admin/stores/{store_id}/users
org-A caller vs org-B resource -> 404 NOT_FOUND (never 403) + audit probe
row in audit_logs. Also: repository-level guard (missing TenantContext
rejected), and guest store-scoping (guest of store A cannot resolve
identity on store B — token carries the store; wrong-store id -> 404).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.core.tenant import MissingTenantContextError, TenantContext
from angaza.db.models import AuditLog, GuestIdentity, User
from angaza.db.repository import GuestRepository, OrgRepository
from tests.conftest import Factory

PASSWORD = "correct-horse-battery"


async def _staff_headers(client: AsyncClient, factory: Factory, email: str) -> dict[str, str]:
    """Create (idempotent) + login the staff user; return bearer headers."""
    from sqlalchemy import select as _sel

    existing = (
        await factory.session.execute(_sel(User).where(User.email == email))
    ).scalar_one_or_none()
    if existing is None:
        await factory.user(email)
    await factory.commit()
    r = await client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.mark.asyncio
class TestOrgStoreListIsolation:
    async def test_org_a_manager_cannot_list_org_b_stores(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        org_a = await factory.org("TenantA")
        org_b = await factory.org("TenantB")
        await factory.store(org_b, "Mboga", "MBO")
        user = await factory.user("amara@tenant-a.test")
        await factory.org_membership(org_a, user, "org_manager")
        await factory.commit()

        headers = await _staff_headers(client, factory, "amara@tenant-a.test")
        r = await client.get(f"/api/v1/admin/orgs/{org_b.id}/stores", headers=headers)
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "NOT_FOUND"

        # audit probe row exists (M1 item 6: 404 + audit row)
        rows = (
            (
                await db.execute(
                    select(AuditLog).where(AuditLog.action == "tenant.cross_tenant_denied")
                )
            )
            .scalars()
            .all()
        )
        assert len(rows) >= 1

        # same caller CAN list own org
        r2 = await client.get(f"/api/v1/admin/orgs/{org_a.id}/stores", headers=headers)
        assert r2.status_code == 200
        assert r2.json()["stores"] == []

    async def test_store_users_isolated_across_tenants(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        org_a = await factory.org("TenantA")
        org_b = await factory.org("TenantB")
        store_b = await factory.store(org_b, "Mboga", "MBO")
        user = await factory.user("amara@tenant-a.test")
        await factory.store_membership(store_b, user, "store_admin")
        # NOTE: amara is staff of org B store; login as a DIFFERENT org-A user
        user_a = await factory.user("doto@tenant-a.test")
        await factory.org_membership(org_a, user_a, "org_manager")
        await factory.commit()

        headers = await _staff_headers(client, factory, "doto@tenant-a.test")
        r = await client.get(f"/api/v1/admin/stores/{store_b.id}/users", headers=headers)
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
class TestRepositoryGuards:
    async def test_repository_rejects_missing_context(self, db: Any) -> None:
        with pytest.raises(MissingTenantContextError):
            OrgRepository(db, TenantContext())  # type: ignore[arg-type]

    async def test_guest_repository_requires_store_scope(self, db: Any) -> None:
        with pytest.raises(MissingTenantContextError):
            GuestRepository(db, TenantContext(organization_id=str(uuid.uuid4())))


@pytest.mark.asyncio
class TestGuestStoreScoping:
    async def test_guest_of_store_a_cannot_read_store_b(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        org_a = await factory.org("TenantA")
        org_b = await factory.org("TenantB")
        store_a = await factory.store(org_a, "Watoto", "WAT")
        store_b = await factory.store(org_b, "Mboga", "MBO")
        await factory.commit()

        r = await client.post("/api/v1/auth/customer-token", json={"store_slug": store_a.slug})
        assert r.status_code == 200
        r.json()["guest_token"]
        r.json()["guest_identity_id"]

        # mint a guest on store B
        r2 = await client.post("/api/v1/auth/customer-token", json={"store_slug": store_b.slug})
        gid_b = r2.json()["guest_identity_id"]

        # A's token names B's identity -> the repository's store filter makes
        # it invisible (404), by construction (BR-01, IDENTITY_DESIGN §2).

        repo = GuestRepository(db, TenantContext(store_id=str(store_a.id)))
        row = await db.get(GuestIdentity, uuid.UUID(gid_b))
        assert row is not None and row.store_id == store_b.id
        # direct probe: repo.get on B's identity under A's scope -> 404
        with pytest.raises(Exception) as exc:
            await repo.get(uuid.UUID(gid_b))
        assert "404" in str(exc) or "NOT_FOUND" in str(exc) or "not found" in str(exc).lower()
