"""Edge-path tests to close M1 coverage on identity/db modules."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import select

from angaza.core.config import Settings
from angaza.db.models import RefreshToken, RefreshTokenStatus, UserStatus
from angaza.modules.identity.passwords import hash_password, verify_password
from angaza.modules.identity.service import IdentityService
from angaza.modules.identity.tokens import TokenService
from tests.conftest import Factory


class TestPasswordPolicy:
    def test_short_password_rejected(self) -> None:
        with pytest.raises(ValueError, match="10 characters"):
            hash_password("short")

    def test_verify_wrong_password(self) -> None:
        h = hash_password("correct-horse-battery")
        assert verify_password(h, "correct-horse-battery")
        assert not verify_password(h, "wrong-horse-battery")

    def test_verify_malformed_hash_fails_closed(self) -> None:
        assert verify_password("not-a-hash", "whatever") is False


@pytest_asyncio.fixture()
async def svc(db: Any) -> IdentityService:
    settings = Settings()
    return IdentityService(db, settings, TokenService(settings))


class TestRefreshEdgePaths:
    async def test_expired_refresh_token_revoked(
        self, db: Any, svc: IdentityService, factory: Factory
    ) -> None:
        user = await factory.user("exp@x.test")
        await factory.commit()
        raw = svc.tokens.new_opaque_token()
        db.add(
            RefreshToken(
                id=uuid.uuid4(),
                user_id=user.id,
                token_hash=svc.tokens.hash_token(raw),
                status=RefreshTokenStatus.active,
                created_at=datetime.now(UTC) - timedelta(days=20),
                expires_at=datetime.now(UTC) - timedelta(days=1),
            )
        )
        await db.commit()
        with pytest.raises(Exception, match=r"expired|Invalid refresh"):
            await svc.refresh(raw_refresh=raw, ip=None, request_id=None)
        row = (
            await db.execute(
                select(RefreshToken).where(RefreshToken.token_hash == svc.tokens.hash_token(raw))
            )
        ).scalar_one()
        assert row.status == RefreshTokenStatus.revoked
        assert row.revoked_reason == "expired"

    async def test_suspended_user_refresh_refused(
        self, db: Any, svc: IdentityService, factory: Factory
    ) -> None:
        user = await factory.user("susp@x.test")
        await factory.commit()
        raw = svc.tokens.new_opaque_token()
        db.add(
            RefreshToken(
                id=uuid.uuid4(),
                user_id=user.id,
                token_hash=svc.tokens.hash_token(raw),
                status=RefreshTokenStatus.active,
                created_at=datetime.now(UTC),
                expires_at=datetime.now(UTC) + timedelta(days=1),
            )
        )
        user.status = UserStatus.suspended
        await db.commit()
        with pytest.raises(Exception, match="Invalid refresh"):
            await svc.refresh(raw_refresh=raw, ip=None, request_id=None)

    async def test_unknown_refresh_token_refused(self, svc: IdentityService) -> None:
        with pytest.raises(Exception, match="Invalid refresh"):
            await svc.refresh(raw_refresh="garbage-token", ip=None, request_id=None)

    async def test_logout_bearer_without_cookie_revokes_all_chains(
        self, db: Any, svc: IdentityService, factory: Factory
    ) -> None:
        user = await factory.user("out@x.test")
        await factory.commit()
        for _ in range(2):
            _u, _access, _exp, _raw = await svc.login(
                email="out@x.test",
                password="correct-horse-battery",
                ip=None,
                user_agent=None,
                request_id=None,
            )
        active = (
            (
                await db.execute(
                    select(RefreshToken).where(
                        RefreshToken.user_id == user.id,
                        RefreshToken.status == RefreshTokenStatus.active,
                    )
                )
            )
            .scalars()
            .all()
        )
        assert len(active) == 2
        await svc.logout(raw_refresh=None, user_id=user.id, request_id=None, ip=None)
        remaining = (
            (
                await db.execute(
                    select(RefreshToken).where(
                        RefreshToken.user_id == user.id,
                        RefreshToken.status == RefreshTokenStatus.active,
                    )
                )
            )
            .scalars()
            .all()
        )
        assert remaining == []

    async def test_logout_with_unknown_cookie_is_noop_audit(
        self, db: Any, svc: IdentityService, factory: Factory
    ) -> None:
        await factory.user("noop@x.test")
        await factory.commit()
        await svc.logout(raw_refresh="does-not-exist", user_id=None, request_id=None, ip=None)
        rows = (await db.execute(select(RefreshToken))).scalars().all()
        assert rows == []


class TestEngineSessionScope:
    async def test_session_scope_rollback_on_error(self) -> None:
        """The real dependency: yields a session; rolls back + re-raises."""
        from angaza.core.config import Settings as S
        from angaza.db import engine as eng
        from angaza.db.engine import session_scope

        eng.init_engine(S())

        class Boom(Exception):
            pass

        async def drive() -> None:
            agen = session_scope()
            session = await agen.__anext__()
            assert session is not None
            try:
                gen_throw = agen.athrow(Boom())
                with pytest.raises(Boom):
                    await gen_throw
            finally:
                with pytest.raises((StopAsyncIteration, RuntimeError)):
                    await agen.__anext__()

        try:
            await drive()
        finally:
            await eng.dispose_engine()
