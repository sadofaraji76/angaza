"""T-S1C-01..12 — role assignment endpoints + scope enforcement (Stage 1C)."""

from __future__ import annotations

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.db.models import AuditLog, OrgUser, StoreUser, User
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


async def _org_manager(
    client: AsyncClient, factory: Factory, email: str, org_name: str = "TenantA"
):
    org = await factory.org(org_name)
    user = await factory.user(email)
    await factory.org_membership(org, user, "org_manager")
    await factory.commit()
    headers = await _staff_headers(client, factory, email)
    return headers, org


@pytest.mark.asyncio
class TestOrgRoleAssignment:
    async def test_assign_org_role_success(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1C-01: org_manager assigns org_manager to existing user."""
        headers, org = await _org_manager(client, factory, "s1c01@tenant-a.test")
        target = await factory.user("s1c01-target@tenant-a.test")
        await factory.commit()

        r = await client.post(
            f"/api/v1/admin/orgs/{org.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "org_manager"},
        )
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["role_code"] == "org_manager"
        assert body["user_id"] == str(target.id)

        m = await db.scalar(
            select(OrgUser).where(
                OrgUser.organization_id == org.id,
                OrgUser.user_id == target.id,
            )
        )
        assert m is not None
        assert m.revoked_at is None

        audit_rows = (
            await db.execute(select(AuditLog).where(AuditLog.action == "role.assign"))
        ).scalars().all()
        assert len(audit_rows) >= 1

    async def test_assign_org_role_duplicate_conflict(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1C-03: duplicate active org membership → 409."""
        headers, org = await _org_manager(client, factory, "s1c03@tenant-a.test")
        target = await factory.user("s1c03-target@tenant-a.test")
        await factory.commit()
        body = {"user_id": str(target.id), "role_code": "org_manager"}

        r1 = await client.post(
            f"/api/v1/admin/orgs/{org.id}/users", headers=headers, json=body
        )
        assert r1.status_code == 201
        r2 = await client.post(
            f"/api/v1/admin/orgs/{org.id}/users", headers=headers, json=body
        )
        assert r2.status_code == 409

    async def test_assign_org_role_invalid_role(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1C-04: invalid role_code → 404."""
        headers, org = await _org_manager(client, factory, "s1c04@tenant-a.test")
        target = await factory.user("s1c04-target@tenant-a.test")
        await factory.commit()
        r = await client.post(
            f"/api/v1/admin/orgs/{org.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "does_not_exist"},
        )
        assert r.status_code == 404

    async def test_assign_org_role_scope_mismatch(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1C-05: store-scope role on org endpoint → 409."""
        headers, org = await _org_manager(client, factory, "s1c05@tenant-a.test")
        target = await factory.user("s1c05-target@tenant-a.test")
        await factory.commit()
        r = await client.post(
            f"/api/v1/admin/orgs/{org.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "store_admin"},
        )
        assert r.status_code == 409
        assert r.json()["error"]["code"] == "ROLE_SCOPE_MISMATCH"

    async def test_assign_org_role_cross_tenant(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1C-07: org_manager A cannot assign to org B → 404."""
        headers_a, _org_a = await _org_manager(client, factory, "s1c07a@tenant-a.test")
        _headers_b, org_b = await _org_manager(
            client, factory, "s1c07b@tenant-b.test", "TenantB"
        )
        target = await factory.user("s1c07-target@tenant-a.test")
        await factory.commit()
        r = await client.post(
            f"/api/v1/admin/orgs/{org_b.id}/users",
            headers=headers_a,
            json={"user_id": str(target.id), "role_code": "org_manager"},
        )
        assert r.status_code == 404

    async def test_assign_platform_scope_role_rejected(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1C-08: platform-scope role via org endpoint → 409 (escalation blocked)."""
        headers, org = await _org_manager(client, factory, "s1c08@tenant-a.test")
        target = await factory.user("s1c08-target@tenant-a.test")
        await factory.commit()
        r = await client.post(
            f"/api/v1/admin/orgs/{org.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "platform_admin"},
        )
        assert r.status_code in (404, 409)
        if r.status_code == 409:
            assert r.json()["error"]["code"] == "ROLE_SCOPE_MISMATCH"


@pytest.mark.asyncio
class TestStoreRoleAssignment:
    async def test_assign_store_role_success(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1C-02: org_manager assigns store_admin to existing user."""
        headers, org = await _org_manager(client, factory, "s1c02@tenant-a.test")
        store = await factory.store(org, "Store S1C", "S1C00001")
        target = await factory.user("s1c02-target@tenant-a.test")
        await factory.commit()

        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "store_admin"},
        )
        assert r.status_code == 201, r.text
        assert r.json()["role_code"] == "store_admin"

        m = await db.scalar(
            select(StoreUser).where(
                StoreUser.store_id == store.id,
                StoreUser.user_id == target.id,
            )
        )
        assert m is not None

    async def test_assign_store_role_permission_gate(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1C-06: picker without users:manage → 403."""
        org = await factory.org("TenantA")
        store = await factory.store(org, "Store P", "S1C00002")
        picker = await factory.user("s1c06-picker@tenant-a.test")
        await factory.store_membership(store, picker, "picker")
        target = await factory.user("s1c06-target@tenant-a.test")
        await factory.commit()
        headers = await _staff_headers(client, factory, "s1c06-picker@tenant-a.test")

        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "operator"},
        )
        assert r.status_code == 403

    async def test_store_admin_assigns_operator_in_own_store(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1C-11: store_admin assigns operator in own store (scope OK)."""
        org = await factory.org("TenantA")
        store = await factory.store(org, "Admin Store", "S1C00003")
        admin = await factory.user("s1c11-admin@tenant-a.test")
        await factory.store_membership(store, admin, "store_admin")
        target = await factory.user("s1c11-target@tenant-a.test")
        await factory.commit()
        headers = await _staff_headers(client, factory, "s1c11-admin@tenant-a.test")

        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "operator"},
        )
        assert r.status_code == 201, r.text
        assert r.json()["role_code"] == "operator"


@pytest.mark.asyncio
class TestRoleUpdateAndRevoke:
    async def test_patch_org_role_updates_membership(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1C-09: PATCH org role → updates role_id."""
        headers, org = await _org_manager(client, factory, "s1c09@tenant-a.test")
        target = await factory.user("s1c09-target@tenant-a.test")
        await factory.commit()

        r = await client.post(
            f"/api/v1/admin/orgs/{org.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "org_manager"},
        )
        assert r.status_code == 201

        rp = await client.patch(
            f"/api/v1/admin/orgs/{org.id}/users/{target.id}",
            headers=headers,
            json={"role_code": "org_manager"},
        )
        assert rp.status_code == 200, rp.text
        assert rp.json()["role_code"] == "org_manager"

    async def test_revoke_org_membership(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1C-10: DELETE org user → revoked_at set, list excludes."""
        headers, org = await _org_manager(client, factory, "s1c10@tenant-a.test")
        target = await factory.user("s1c10-target@tenant-a.test")
        await factory.commit()

        r = await client.post(
            f"/api/v1/admin/orgs/{org.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "org_manager"},
        )
        assert r.status_code == 201

        rd = await client.delete(
            f"/api/v1/admin/orgs/{org.id}/users/{target.id}", headers=headers
        )
        assert rd.status_code == 204

        m = await db.scalar(
            select(OrgUser).where(
                OrgUser.organization_id == org.id,
                OrgUser.user_id == target.id,
            )
        )
        assert m is not None
        assert m.revoked_at is not None

        list_r = await client.get(f"/api/v1/admin/orgs/{org.id}/users", headers=headers)
        assert list_r.status_code == 200
        assert all(u["user_id"] != str(target.id) for u in list_r.json()["users"])


@pytest.mark.asyncio
class TestMembershipAudit:
    async def test_audit_rows_for_assign_update_revoke(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1C-12: role.assign, role.update, role.revoke audit rows exist."""
        headers, org = await _org_manager(client, factory, "s1c12@tenant-a.test")
        target = await factory.user("s1c12-target@tenant-a.test")
        await factory.commit()

        await client.post(
            f"/api/v1/admin/orgs/{org.id}/users",
            headers=headers,
            json={"user_id": str(target.id), "role_code": "org_manager"},
        )
        await client.patch(
            f"/api/v1/admin/orgs/{org.id}/users/{target.id}",
            headers=headers,
            json={"role_code": "org_manager"},
        )
        await client.delete(
            f"/api/v1/admin/orgs/{org.id}/users/{target.id}", headers=headers
        )

        rows = (
            await db.execute(
                select(AuditLog).where(
                    AuditLog.action.in_(["role.assign", "role.update", "role.revoke"])
                )
            )
        ).scalars().all()
        actions = {r.action for r in rows}
        assert actions == {"role.assign", "role.update", "role.revoke"}
