"""TenantRepository — mandatory tenant-scoped data access (ADR-002).

Design guarantees (TESTING.md §3.2):
  * constructing/using a tenant-scoped repository without a TenantContext
    raises (unscoped reads impossible to construct);
  * every SELECT on tenant-owned tables filters by organization_id (and
    store_id where applicable) from the context — never from client input;
  * a row from another tenant is indistinguishable from a missing row (404).

The M1 surface covers the tenant-owned tables that exist at M1. New tables
join their module's repository in later phases; the base enforces the same
rules for each.
"""

from __future__ import annotations

import uuid
from typing import Any, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.errors import NotFoundError
from ..core.tenant import MissingTenantContextError, TenantContext
from .models import (
    AuditLog,
    GuestIdentity,
    Organization,
    OrgUser,
    RefreshToken,
    Store,
    StoreUser,
    User,
)

ModelT = TypeVar("ModelT")

# Tables whose rows are tenant-owned (DATABASE_SCHEMA §5 matrix).
ORG_SCOPED = {Organization}
ORG_AND_STORE_SCOPED = {Store}
USER_OWNED = {RefreshToken}  # owner-checked via explicit user_id filters
GUEST_OWNED = {GuestIdentity}


class TenantRepository:
    """Base repository: refuses construction without explicit context."""

    def __init__(self, session: AsyncSession, context: TenantContext) -> None:
        if context.organization_id is None and context.store_id is None and context.user_id is None:
            raise MissingTenantContextError(
                "TenantRepository requires a TenantContext with at least one scope id"
            )
        self.session = session
        self.ctx = context

    # -- helpers ----------------------------------------------------------

    def _scoped(self, stmt, model: type[ModelT]):  # type: ignore[no-untyped-def]
        """Apply context filters for tenant-owned models (defense layer 1)."""
        if model in ORG_SCOPED:
            stmt = stmt.where(model.organization_id == self.ctx.require_org())  # type: ignore[attr-defined]
        elif model in ORG_AND_STORE_SCOPED:
            stmt = stmt.where(
                (model.organization_id == self.ctx.require_org())  # type: ignore[attr-defined]
                & (model.id == self.ctx.store_id)  # type: ignore[attr-defined]
            )
        return stmt


class OrgRepository(TenantRepository):
    """Org-scoped reads (org row itself, stores list, membership)."""

    async def get_organization(self, org_id: uuid.UUID) -> Organization:
        # normalize: ctx ids may be str (JWT) while org_id is UUID (path)
        import uuid as _u

        ctx_org = _u.UUID(self.ctx.require_org())
        if ctx_org != org_id:
            raise NotFoundError()
        org = await self.session.get(Organization, org_id)
        if org is None:
            raise NotFoundError()
        return org

    async def list_stores(self) -> list[Store]:
        import uuid as _u

        stmt = select(Store).where(Store.organization_id == _u.UUID(self.ctx.require_org()))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_store(self, store_id: uuid.UUID) -> Store:
        store = await self.session.get(Store, store_id)
        import uuid as _u

        if store is None or store.organization_id != _u.UUID(self.ctx.require_org()):
            raise NotFoundError()
        return store


class UserRepository(TenantRepository):
    """Staff membership reads within the caller's scope."""

    async def store_staff(self, store_id: uuid.UUID) -> list[User]:
        store = await self.session.get(Store, store_id)
        import uuid as _u

        if store is None or store.organization_id != _u.UUID(self.ctx.require_org()):
            raise NotFoundError()
        stmt = (
            select(User)
            .join(StoreUser, StoreUser.user_id == User.id)
            .where(
                StoreUser.store_id == store_id,
                StoreUser.revoked_at.is_(None),
            )
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def org_staff(self, org_id: uuid.UUID) -> list[User]:
        import uuid as _u

        if _u.UUID(self.ctx.require_org()) != org_id:
            raise NotFoundError()
        stmt = (
            select(User)
            .join(OrgUser, OrgUser.user_id == User.id)
            .where(OrgUser.organization_id == org_id, OrgUser.revoked_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class GuestRepository(TenantRepository):
    """Store-scoped guest identity access (IDENTITY_DESIGN §2)."""

    def __init__(self, session: AsyncSession, context: TenantContext) -> None:
        if context.store_id is None:
            raise MissingTenantContextError("GuestRepository requires a store-scoped TenantContext")
        super().__init__(session, context)

    async def get(self, guest_identity_id: uuid.UUID) -> GuestIdentity:
        gi = await self.session.get(GuestIdentity, guest_identity_id)
        from datetime import UTC, datetime

        assert self.ctx.store_id is not None  # constructor guarantees
        ctx_store = uuid.UUID(self.ctx.store_id)
        if (
            gi is None
            or gi.store_id != ctx_store
            or gi.revoked_at is not None
            or gi.expires_at <= datetime.now(UTC)  # expired -> invisible
        ):
            raise NotFoundError()
        return gi


class AuditRepository:
    """Append-only audit writer (DATABASE_SCHEMA §4.12; no update paths)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self,
        *,
        action: str,
        actor_type: str,
        organization_id: uuid.UUID | None = None,
        store_id: uuid.UUID | None = None,
        actor_user_id: uuid.UUID | None = None,
        target_type: str | None = None,
        target_id: uuid.UUID | None = None,
        before: dict[str, Any] | None = None,
        after: dict[str, Any] | None = None,
        request_id: str | None = None,
        ip: str | None = None,
    ) -> AuditLog:
        row = AuditLog(
            id=uuid.uuid4(),
            action=action,
            actor_type=actor_type,
            organization_id=organization_id,
            store_id=store_id,
            actor_user_id=actor_user_id,
            target_type=target_type,
            target_id=target_id,
            before=before,
            after=after,
            request_id=request_id,
            ip=ip,
        )
        self.session.add(row)
        return row
