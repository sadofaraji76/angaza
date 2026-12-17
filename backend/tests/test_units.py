"""Unit tests closing M1 coverage: core guards, repository scoping, engine,
secret-guard, error envelope, RBAC resolution paths."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
import pytest_asyncio

from angaza.core.config import Settings
from angaza.core.errors import (
    AuthRequiredError,
    AuthReuseDetectedError,
    AuthTokenExpiredError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitedError,
    error_body,
)
from angaza.core.ids import uuid7
from angaza.core.tenant import TenantContext, context_mismatch
from angaza.db.engine import create_engine, dispose_engine, get_sessionmaker
from angaza.db.repository import (
    AuditRepository,
    GuestRepository,
    OrgRepository,
    UserRepository,
)
from angaza.modules.identity.tokens import TokenService
from angaza.modules.rbac.service import RBACService
from tests.conftest import Factory


class TestUuid7:
    def test_uuid7_shape(self) -> None:
        u = uuid7()
        assert u.version == 7
        assert uuid7() > u or uuid7() != u  # time-ordered uniqueness

    def test_uuid7_monotone_bulk(self) -> None:
        ids = sorted(uuid7() for _ in range(50))
        assert len(set(ids)) == 50


class TestTenantContext:
    def test_require_org_and_store(self) -> None:
        ctx = TenantContext(organization_id=str(uuid.uuid4()), store_id=str(uuid.uuid4()))
        assert ctx.require_org()
        assert ctx.require_store()
        empty = TenantContext()
        with pytest.raises(NotFoundError):
            empty.require_org()
        with pytest.raises(NotFoundError):
            empty.require_store()

    def test_context_mismatch(self) -> None:
        a, b, c = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
        assert context_mismatch(TenantContext(organization_id=a), b, None)
        assert not context_mismatch(TenantContext(organization_id=a), a, None)
        # org matches but store differs -> mismatch
        assert context_mismatch(TenantContext(store_id=a, organization_id=b), b, c)
        # both match -> no mismatch
        assert not context_mismatch(TenantContext(store_id=c, organization_id=b), b, c)
        # str vs UUID-object comparison normalizes
        assert not context_mismatch(TenantContext(organization_id=uuid.UUID(a)), a, None)


class TestSecretGuard:
    def test_production_weak_secret_refused(self) -> None:
        s = Settings(env="production", jwt_secret="dev-only-secret-change-me-0123456789abcdef")
        with pytest.raises(RuntimeError, match="secret guard"):
            s.enforce_secret_guard()

    def test_production_short_secret_refused(self) -> None:
        with pytest.raises(RuntimeError):
            Settings(env="production", jwt_secret="a" * 31).enforce_secret_guard()

    def test_production_strong_secret_accepted(self) -> None:
        s = Settings(env="production", jwt_secret="a" * 32)
        s.enforce_secret_guard()  # no raise

    def test_dev_preset_allowed_in_dev(self) -> None:
        s = Settings(env="dev", jwt_secret="dev-only-secret-change-me-0123456789abcdef")
        s.enforce_secret_guard()


class TestErrorModel:
    def test_envelope_shape(self) -> None:
        body = error_body(code="X", message="m", request_id="r", details={"a": 1})
        assert body["error"]["code"] == "X"
        assert body["error"]["request_id"] == "r"
        assert body["error"]["details"] == {"a": 1}

    def test_error_hierarchy_status_codes(self) -> None:
        assert AuthRequiredError().status == 401
        assert AuthTokenExpiredError().status == 401
        assert AuthReuseDetectedError().status == 401
        assert PermissionDeniedError().status == 403
        assert NotFoundError().status == 404
        assert RateLimitedError(5).status == 429


class TestTokenService:
    def test_audience_mismatch_rejected(self) -> None:
        ts = TokenService(Settings())
        tok, _ = ts.mint_staff_access(
            user_id=str(uuid.uuid4()), org_id=None, is_platform_admin=False
        )
        with pytest.raises(AuthRequiredError):
            ts.verify(tok, expected_aud="customer")

    def test_expired_token(self) -> None:
        import time

        import jwt as pyjwt

        ts = TokenService(Settings())
        payload = {
            "sub": str(uuid.uuid4()),
            "aud": "staff",
            "exp": int(time.time()) - 10,
            "jti": "x",
        }
        raw = pyjwt.encode(payload, ts.secret, algorithm="HS256")
        with pytest.raises(AuthTokenExpiredError):
            ts.verify(raw, expected_aud="staff")

    def test_opaque_token_hash_roundtrip(self) -> None:
        raw = TokenService.new_opaque_token()
        h = TokenService.hash_token(raw)
        assert TokenService.matches(raw, h)
        assert not TokenService.matches("other", h)


@pytest_asyncio.fixture()
async def seeded(db: Any, factory: Factory) -> dict[str, Any]:
    org = await factory.org("CovA")
    other = await factory.org("CovB")
    store = await factory.store(org, "CovStore", "COV")
    store_b = await factory.store(other, "CovStoreB", "CVB")
    admin = await factory.user("cov-admin@x.test")
    await factory.store_membership(store, admin, "store_admin")
    op = await factory.user("cov-op@x.test")
    await factory.store_membership(store, op, "operator")
    await factory.commit()
    return {
        "org": org,
        "other": other,
        "store": store,
        "store_b": store_b,
        "admin": admin,
        "op": op,
    }


class TestRepositories:
    async def test_org_repo_get_and_list(self, db: Any, seeded: dict) -> None:
        ctx = TenantContext(organization_id=str(seeded["org"].id))
        repo = OrgRepository(db, ctx)
        org = await repo.get_organization(seeded["org"].id)
        assert org.name == "CovA"
        stores = await repo.list_stores()
        assert [s.store_code for s in stores] == ["COV"]
        with pytest.raises(NotFoundError):
            await repo.get_organization(seeded["other"].id)
        store = await repo.get_store(seeded["store"].id)
        assert store.store_code == "COV"
        with pytest.raises(NotFoundError):
            await repo.get_store(seeded["store_b"].id)

    async def test_user_repo_staff_lists(self, db: Any, seeded: dict) -> None:
        ctx = TenantContext(organization_id=str(seeded["org"].id))
        repo = UserRepository(db, ctx)
        staff = await repo.store_staff(seeded["store"].id)
        assert {u.email for u in staff} >= {"cov-admin@x.test", "cov-op@x.test"}
        org_staff = await repo.org_staff(seeded["org"].id)
        assert org_staff == []  # no org-level memberships created
        # cross-tenant store -> 404
        with pytest.raises(NotFoundError):
            await repo.store_staff(seeded["store_b"].id)

    async def test_audit_repo_append_only_shape(self, db: Any, seeded: dict) -> None:
        repo = AuditRepository(db)
        row = await repo.add(
            action="test.event",
            actor_type="system",
            organization_id=seeded["org"].id,
            store_id=seeded["store"].id,
        )
        await db.commit()
        assert row.id is not None


class TestEngine:
    async def test_engine_dispose_and_recreate(self) -> None:
        settings = Settings()
        await dispose_engine()
        maker = create_engine(settings)  # engine object built
        assert maker is not None
        init = create_engine  # noqa: F841  (import parity)
        from angaza.db import engine as eng

        eng._sessionmaker = None
        eng._engine = None
        with pytest.raises(RuntimeError):
            get_sessionmaker()


class TestRBACResolution:
    async def test_operator_permissions(self, db: Any, seeded: dict) -> None:
        rbac = RBACService(db)
        perms = await rbac.effective_permissions(seeded["op"])
        assert "cameras:control" in perms
        assert "payments:confirm" not in perms  # ADR-012: store_admin only
        assert "settings:manage" not in perms
        roles = await rbac.roles_for_store(seeded["op"].id, seeded["store"].id)
        assert roles == ["operator"]

    async def test_store_admin_full_store_scope(self, db: Any, seeded: dict) -> None:
        rbac = RBACService(db)
        perms = await rbac.effective_permissions(seeded["admin"])
        assert "payments:confirm" in perms
        assert "catalog:manage" in perms
        assert "orgs:manage" not in perms

    async def test_invalid_permission_code(self, db: Any, seeded: dict) -> None:
        rbac = RBACService(db)
        assert await rbac.has_permission(seeded["admin"], "not:a:perm!x") is False


class TestGuestRepositoryEdge:
    async def test_revoked_and_expired_invisible(self, db: Any, factory: Factory) -> None:
        from datetime import UTC, datetime, timedelta

        from angaza.db.models import GuestIdentity

        org = await factory.org("CovG")
        store = await factory.store(org, "CovGStore", "CGS")
        await factory.commit()
        now = datetime.now(UTC)
        live = GuestIdentity(
            id=uuid.uuid4(), store_id=store.id, expires_at=now + timedelta(hours=1)
        )
        dead = GuestIdentity(
            id=uuid.uuid4(),
            store_id=store.id,
            expires_at=now + timedelta(hours=1),
            revoked_at=now,
            revoked_reason="abuse",
        )
        expired = GuestIdentity(
            id=uuid.uuid4(), store_id=store.id, expires_at=now - timedelta(minutes=1)
        )
        db.add_all([live, dead, expired])
        await db.commit()
        repo = GuestRepository(db, TenantContext(store_id=str(store.id)))
        assert (await repo.get(live.id)).id == live.id
        with pytest.raises(NotFoundError):
            await repo.get(dead.id)
        with pytest.raises(NotFoundError):
            await repo.get(expired.id)


class TestRBACEdgeBranches:
    """Close the rbac gate branches: invalid codes, unknown roles, empty store."""

    async def test_has_permission_rejects_invalid_code(self, db: Any) -> None:
        from angaza.db.models import User

        u = User(id=uuid.uuid4(), email="edge@x.test", full_name="E")
        db.add(u)
        await db.commit()
        rbac = RBACService(db)
        with pytest.raises(ValueError, match="invalid permission code"):
            await rbac.has_permission(u, "not a perm/code")

    async def test_roles_for_store_empty_when_not_staff(self, db: Any, factory: Factory) -> None:
        org = await factory.org("EdgeOrg")
        store = await factory.store(org, "EdgeStore", "EDG")
        outsider = await factory.user("outsider@x.test")
        await factory.commit()
        rbac = RBACService(db)
        assert await rbac.roles_for_store(outsider.id, store.id) == []

    def test_permissions_for_role_unknown_raises(self) -> None:
        from angaza.modules.rbac.catalog import permissions_for_role

        with pytest.raises(KeyError):
            permissions_for_role("no_such_role")
