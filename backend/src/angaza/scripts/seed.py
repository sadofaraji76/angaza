"""Idempotent role/permission seed (DATABASE_SCHEMA §6; T-RBAC-05 parity).

Seeds exactly the ROLE_SEED / PERMISSION_CATALOG from rbac.catalog (single
source: PERMISSIONS.md v0.2.0 §2). Safe to run repeatedly: existing rows are
matched by code; missing grants are inserted; extra grants are NOT deleted
(custom roles arrive in Phase 7).
"""

from __future__ import annotations

import asyncio
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from sqlalchemy import select

from angaza.core.config import get_settings
from angaza.db.engine import init_engine
from angaza.db.models import Permission, Role, RolePermission, RoleScope
from angaza.modules.rbac.catalog import PERMISSION_CATALOG, ROLE_SEED


async def seed() -> dict[str, int]:
    maker = init_engine(get_settings())
    async with maker() as session:
        # permissions
        existing_perms = {
            p.code: p.id for p in (await session.execute(select(Permission))).scalars()
        }
        added_perms = 0
        for code in PERMISSION_CATALOG:
            if code not in existing_perms:
                session.add(Permission(id=uuid.uuid4(), code=code, description=code))
                added_perms += 1
        await session.flush()
        perm_ids = {p.code: p.id for p in (await session.execute(select(Permission))).scalars()}

        # roles
        existing_roles = {r.code: r.id for r in (await session.execute(select(Role))).scalars()}
        added_roles = 0
        for code, name, scope, _perms in ROLE_SEED:
            if code not in existing_roles:
                session.add(
                    Role(
                        id=uuid.uuid4(),
                        code=code,
                        name=name,
                        scope=RoleScope(scope),
                        is_system=True,
                    )
                )
                added_roles += 1
        await session.flush()
        role_ids = {r.code: r.id for r in (await session.execute(select(Role))).scalars()}

        # grants
        existing_grants = {
            (rp.role_id, rp.permission_id)
            for rp in (await session.execute(select(RolePermission))).scalars()
        }
        added_grants = 0
        for code, _name, _scope, perms in ROLE_SEED:
            for perm in perms:
                key = (role_ids[code], perm_ids[perm])
                if key not in existing_grants:
                    session.add(RolePermission(role_id=key[0], permission_id=key[1]))
                    added_grants += 1

        await session.commit()
        return {
            "permissions_total": len(perm_ids),
            "permissions_added": added_perms,
            "roles_total": len(role_ids),
            "roles_added": added_roles,
            "grants_added": added_grants,
        }


def main() -> None:
    result = asyncio.run(seed())
    print(f"seed complete: {result}")


if __name__ == "__main__":
    main()
