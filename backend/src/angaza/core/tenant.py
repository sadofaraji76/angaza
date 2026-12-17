"""TenantContext — per-request tenant scope (ADR-002).

The context is the single source of scoping for TenantRepository: endpoints
set it explicitly; the repository refuses to serve tenant-owned data without
it. Tenant-owned means organization_id/store_id columns on rows (DATABASE_
SCHEMA.md §5 matrix) — /auth endpoints are excluded (identity surface).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from .errors import NotFoundError


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Immutable per-request tenant scope. None means platform-level.

    Ids are stored as str for JWT/JSON friendliness; helpers normalize
    UUID objects on the way in.
    """

    organization_id: str | None = None
    store_id: str | None = None
    user_id: str | None = None

    def __post_init__(self) -> None:
        import uuid as _u

        object.__setattr__(
            self,
            "organization_id",
            str(self.organization_id)
            if isinstance(self.organization_id, _u.UUID)
            else self.organization_id,
        )
        object.__setattr__(
            self,
            "store_id",
            str(self.store_id) if isinstance(self.store_id, _u.UUID) else self.store_id,
        )
        object.__setattr__(
            self,
            "user_id",
            str(self.user_id) if isinstance(self.user_id, _u.UUID) else self.user_id,
        )

    def require_org(self) -> str:
        if self.organization_id is None:
            raise NotFoundError()
        return self.organization_id

    def require_store(self) -> str:
        if self.store_id is None:
            raise NotFoundError()
        return self.store_id


# Cross-tenant attempts return 404, never 403 — same response shape as an
# unknown resource, so existence does not leak (BR-01; TESTING §3.2).


MISSING_CONTEXT_MSG: Final = (
    "TenantContext missing: tenant-scoped repository requires an explicit scope."
)


class MissingTenantContextError(RuntimeError):
    """Raised when a TenantRepository is constructed without a scope.

    Repository-level guarantee (TESTING.md §3.2): unscoped reads impossible
    to construct.
    """


def context_mismatch(ctx: TenantContext, organization_id: str | None, store_id: str | None) -> bool:
    """True when row tenant does not match request context -> 404 path.

    Ids normalize through uuid.UUID so str (JWT claims, path params) and
    UUID (ORM rows) compare correctly.
    """
    import uuid as _uuid

    def _norm(v: str | _uuid.UUID | None) -> str | None:
        if v is None:
            return None
        return str(v) if isinstance(v, _uuid.UUID) else str(_uuid.UUID(str(v)))

    if organization_id is not None and _norm(ctx.organization_id) != _norm(organization_id):
        return True
    if store_id is not None and _norm(ctx.store_id) != _norm(store_id):
        return True
    return False
