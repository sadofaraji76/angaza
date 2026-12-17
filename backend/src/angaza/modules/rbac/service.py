"""RBAC service: resolve a caller's effective permissions (FR-RBAC-01/05).

Resolution order for staff: platform_admin flag -> full catalog; otherwise
union of role permissions across org-scoped (org_users) and store-scoped
(store_users) memberships. Guests/customers resolve from the guest role seed
— store-scoped by construction.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.models import OrgUser, Permission, Role, RolePermission, StoreUser, User
from .catalog import ALL_PERMISSIONS, permissions_for_role

# Guests hold the customer permission set (D-6) — nothing else.
GUEST_PERMISSIONS = permissions_for_role("guest")


class RBACService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def effective_permissions(self, user: User) -> frozenset[str]:
        """All permission codes the user holds across every membership."""
        if user.is_platform_admin:
            return frozenset(ALL_PERMISSIONS)

        # Membership join: roles attached via store_users or org_users.
        store_role_ids = select(StoreUser.role_id).where(
            StoreUser.user_id == user.id, StoreUser.revoked_at.is_(None)
        )
        org_role_ids = select(OrgUser.role_id).where(
            OrgUser.user_id == user.id, OrgUser.revoked_at.is_(None)
        )
        stmt = (
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id.in_(store_role_ids.union(org_role_ids)))
        )
        rows = (await self.session.execute(stmt)).scalars().all()
        return frozenset(rows)

    async def has_permission(self, user: User, permission: str) -> bool:
        """Single permission check (the M1 rbac primitive)."""
        if "/" in permission or " " in permission:
            raise ValueError("invalid permission code")
        if user.is_platform_admin:
            return True
        return permission in await self.effective_permissions(user)

    async def roles_for_store(self, user_id: uuid.UUID, store_id: uuid.UUID) -> list[str]:
        """Role codes the user holds in one store (scope guards, P1)."""
        stmt = (
            select(Role.code)
            .join(StoreUser, StoreUser.role_id == Role.id)
            .where(
                StoreUser.user_id == user_id,
                StoreUser.store_id == store_id,
                StoreUser.revoked_at.is_(None),
            )
        )
        return list((await self.session.execute(stmt)).scalars().all())
