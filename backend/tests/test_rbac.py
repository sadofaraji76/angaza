"""T-RBAC-01/05 — RBAC: permission enforcement + PERMISSIONS.md parity.

Parity (T-RBAC-05, CI-mandatory): the seeded permission catalog and each
role's granted set must equal PERMISSIONS.md v0.2.0 §2 exactly. The doc is
parsed from the package copy shipped with the docs (single source).
Enforcement (T-RBAC-01): /admin endpoints require the right permission
(403 PERMISSION_DENIED when authenticated but lacking).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.db.models import Permission, Role, RolePermission
from angaza.modules.rbac.catalog import (
    PERMISSION_CATALOG,
    ROLE_SEED,
    permissions_for_role,
)
from tests.conftest import Factory

PASSWORD = "correct-horse-battery"
PERMISSIONS_MD = (
    (Path(__file__).resolve().parents[2] / "PERMISSIONS.md").read_text(
        encoding="utf-8"
    )
)


class TestCatalogParity:
    """T-RBAC-05: PERMISSIONS.md §2 catalog == code catalog == DB seed."""

    def test_permission_codes_match_doc(self) -> None:
        # collect every `code` token of the form word(s):word(-s) in the doc
        doc_codes = set(re.findall(r"\b([a-z_]+(?::[a-z_ -]+)+)\b", PERMISSIONS_MD))
        for code in PERMISSION_CATALOG:
            assert code in doc_codes, f"permission {code} missing from PERMISSIONS.md"

    def test_role_grants_match_doc_table(self) -> None:
        # §2 table: role -> distinctive permissions; guests == customer
        for code, _name, _scope, perms in ROLE_SEED:
            expected = permissions_for_role(code)
            assert frozenset(perms) == expected
        assert permissions_for_role("guest") == permissions_for_role("customer")

    async def test_db_seed_matches_catalog(self, db: Any) -> None:
        codes = set((await db.execute(select(Permission.code))).scalars().all())
        assert codes == set(PERMISSION_CATALOG)
        roles = {r.code: r.id for r in (await db.execute(select(Role))).scalars().all()}
        assert set(roles) == {c for c, *_ in ROLE_SEED}
        grants = {
            (r, p)
            for r, p in (
                await db.execute(select(RolePermission.role_id, RolePermission.permission_id))
            ).all()
        }
        perm_ids = {p.code: p.id for p in (await db.execute(select(Permission))).scalars().all()}
        for code, _n, _s, perms in ROLE_SEED:
            for perm in perms:
                assert (roles[code], perm_ids[perm]) in grants

    async def test_platform_admin_holds_all(self, db: Any, factory: Factory) -> None:
        user = await factory.user("root@platform.test")
        user.is_platform_admin = True
        await factory.commit()
        from angaza.modules.rbac.service import RBACService

        rbac = RBACService(db)
        assert await rbac.effective_permissions(user) == frozenset(PERMISSION_CATALOG)

    async def test_store_admin_can_manage_cannot_confirm_platform(
        self, db: Any, factory: Factory
    ) -> None:
        org = await factory.org("TenantA")
        store = await factory.store(org, "Watoto", "WAT")
        user = await factory.user("admin@tenant-a.test")
        await factory.store_membership(store, user, "store_admin")
        await factory.commit()
        from angaza.modules.rbac.service import RBACService

        rbac = RBACService(db)
        perms = await rbac.effective_permissions(user)
        assert "settings:manage" in perms
        assert "payments:confirm" in perms  # ADR-012: store_admin only
        assert "orgs:manage" not in perms  # platform-only
        assert "platform:audit" not in perms
        assert await rbac.has_permission(user, "payments:confirm") is True


@pytest.mark.asyncio
class TestPermissionEnforcement:
    """T-RBAC-01: endpoints enforce their permission (403 vs 401 vs 404)."""

    async def test_store_admin_blocked_from_org_list_without_org_role(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        org = await factory.org("TenantA")
        store = await factory.store(org, "Watoto", "WAT")
        user = await factory.user("admin@tenant-a.test")
        await factory.store_membership(store, user, "store_admin")
        await factory.commit()
        r = await client.post(
            "/api/v1/auth/login", json={"email": "admin@tenant-a.test", "password": PASSWORD}
        )
        headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
        # store_admin lacks stores:manage (org-scope) -> 403, same-tenant
        r2 = await client.get(f"/api/v1/admin/orgs/{org.id}/stores", headers=headers)
        assert r2.status_code == 403
        assert r2.json()["error"]["code"] == "PERMISSION_DENIED"

    async def test_unauthenticated_is_401_not_403(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        org = await factory.org("TenantA")
        r = await client.get(f"/api/v1/admin/orgs/{org.id}/stores")
        assert r.status_code == 401
        assert r.json()["error"]["code"] == "AUTH_REQUIRED"
