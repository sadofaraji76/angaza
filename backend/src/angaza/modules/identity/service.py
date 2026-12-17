"""Identity service: login, refresh rotation + reuse detection, logout,
guest identity mint (FR-IDN-02/03/05/06; IDENTITY_DESIGN §2-4; ADR-011).

Transaction boundaries: every state-changing method commits on success
(the session is request-scoped; the caller does not commit).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import Settings
from ...core.errors import (
    AuthRequiredError,
    AuthReuseDetectedError,
    NotFoundError,
)
from ...db.models import (
    GuestIdentity,
    RefreshToken,
    RefreshTokenStatus,
    Store,
    StoreSetting,
    User,
    UserStatus,
)
from ...db.repository import AuditRepository
from .passwords import dummy_hash, verify_password
from .tokens import TokenService


class IdentityService:
    def __init__(self, session: AsyncSession, settings: Settings, tokens: TokenService) -> None:
        self.session = session
        self.settings = settings
        self.tokens = tokens
        self.audit = AuditRepository(session)

    # ------------------------------------------------------------------ login

    async def login(
        self,
        *,
        email: str,
        password: str,
        ip: str | None,
        user_agent: str | None,
        request_id: str | None,
    ) -> tuple[User, str, datetime, str]:
        """Staff login -> (user, access_token, access_exp, refresh_raw).

        FR-IDN-05: identical error/timing for unknown user vs wrong password.
        """
        stmt = select(User).where(
            User.email == email.strip().lower(),
            User.deleted_at.is_(None),
        )
        user = (await self.session.execute(stmt)).scalar_one_or_none()

        # Constant-time branch: verify against the dummy hash when the user
        # does not exist, then fail with the same 401 either way.
        if user is None or user.password_hash is None:
            verify_password(dummy_hash(), password)
            raise AuthRequiredError("Invalid credentials.")

        if user.status != UserStatus.active:
            # Same external error shape; do not reveal account state.
            raise AuthRequiredError("Invalid credentials.")

        if not verify_password(user.password_hash, password):
            raise AuthRequiredError("Invalid credentials.")

        refresh_raw = self.tokens.new_opaque_token()
        now = datetime.now(UTC)
        row = RefreshToken(
            id=uuid.uuid4(),
            user_id=user.id,
            token_hash=self.tokens.hash_token(refresh_raw),
            status=RefreshTokenStatus.active,
            created_at=now,
            expires_at=now + timedelta(days=self.settings.refresh_token_days),
            ip=ip,
            user_agent=user_agent,
        )
        self.session.add(row)
        await self.audit.add(
            action="auth.login",
            actor_type="user",
            actor_user_id=user.id,
            request_id=request_id,
            ip=ip,
        )
        await self.session.commit()

        access, access_exp = self.tokens.mint_staff_access(
            user_id=str(user.id),
            org_id=None,  # org binding resolved per-request from memberships
            is_platform_admin=user.is_platform_admin,
        )
        return user, access, access_exp, refresh_raw

    # ---------------------------------------------------------------- refresh

    async def refresh(
        self,
        *,
        raw_refresh: str,
        ip: str | None,
        request_id: str | None,
    ) -> tuple[User, str, datetime, str]:
        """Rotate a refresh token; detect reuse of a rotated/revoked token.

        ADR-011: presenting a rotated/revoked token revokes the ENTIRE chain
        (parent walk), audit-logs auth.refresh_reuse_detected, returns 401
        AUTH_REUSE_DETECTED. Only the newest token in a chain stays valid.

        Concurrency (re-audit finding 2): the token row is read with
        SELECT ... FOR UPDATE. Two simultaneous refreshes of the SAME token
        serialize on the row lock: the first commits its rotation; the
        second re-reads the committed row, sees status='rotated' and runs
        the full reuse protocol (chain revoke + audit + 401). Exactly one
        rotation can ever succeed per presented token.
        """
        token_hash = self.tokens.hash_token(raw_refresh)
        row = (
            await self.session.execute(
                select(RefreshToken)
                .where(RefreshToken.token_hash == token_hash)
                .with_for_update()  # row-level lock: serialize same-token refreshes
            )
        ).scalar_one_or_none()

        if row is None:
            raise AuthRequiredError("Invalid refresh token.")

        now = datetime.now(UTC)

        if row.status != RefreshTokenStatus.active:
            # Reuse detected: revoke the whole chain, audit, 401.
            await self._revoke_chain(row, reason="reuse_detected", now=now)
            await self.audit.add(
                action="auth.refresh_reuse_detected",
                actor_type="user",
                actor_user_id=row.user_id,
                request_id=request_id,
                ip=ip,
            )
            await self.session.commit()
            raise AuthReuseDetectedError()

        if row.expires_at < now:
            row.status = RefreshTokenStatus.revoked
            row.revoked_at = now
            row.revoked_reason = "expired"
            await self.session.commit()
            raise AuthRequiredError("Refresh token expired.")

        user = await self.session.get(User, row.user_id)
        if user is None or user.status != UserStatus.active or user.deleted_at is not None:
            raise AuthRequiredError("Invalid refresh token.")

        # Rotate: old -> rotated, new child row becomes the valid one.
        new_raw = self.tokens.new_opaque_token()
        new_row = RefreshToken(
            id=uuid.uuid4(),
            user_id=row.user_id,
            token_hash=self.tokens.hash_token(new_raw),
            parent_id=row.id,
            status=RefreshTokenStatus.active,
            created_at=now,
            expires_at=now + timedelta(days=self.settings.refresh_token_days),
            ip=ip,
            user_agent=row.user_agent,
        )
        self.session.add(new_row)
        await self.session.flush()  # child row exists before parent references it
        row.status = RefreshTokenStatus.rotated
        row.rotated_at = now
        row.replaced_by_id = new_row.id
        await self.session.commit()

        access, access_exp = self.tokens.mint_staff_access(
            user_id=str(user.id),
            org_id=None,
            is_platform_admin=user.is_platform_admin,
        )
        return user, access, access_exp, new_raw

    async def _revoke_chain(self, row: RefreshToken, *, reason: str, now: datetime) -> None:
        """Walk parent links revoking every ancestor (ADR-011 chain revoke)."""
        seen: set[uuid.UUID] = set()
        current: RefreshToken | None = row
        while current is not None and current.id not in seen:
            seen.add(current.id)
            if current.status != RefreshTokenStatus.revoked:
                current.status = RefreshTokenStatus.revoked
                current.revoked_at = now
                current.revoked_reason = reason
            child = (
                await self.session.execute(
                    select(RefreshToken).where(RefreshToken.parent_id == current.id)
                )
            ).scalar_one_or_none()
            current = child

    # ----------------------------------------------------------------- logout

    async def logout(
        self,
        *,
        raw_refresh: str | None,
        user_id: uuid.UUID | None,
        request_id: str | None,
        ip: str | None,
    ) -> None:
        """Revoke the presented chain (FR-IDN-02; IDENTITY_DESIGN §4).

        Guest session tickets + WS sockets are a P4 concern (tables do not
        exist at M1); the revoke call site is the same seam.
        """
        now = datetime.now(UTC)
        if raw_refresh is not None:
            row = (
                await self.session.execute(
                    select(RefreshToken).where(
                        RefreshToken.token_hash == self.tokens.hash_token(raw_refresh)
                    )
                )
            ).scalar_one_or_none()
            if row is not None:
                await self._revoke_chain(row, reason="logout", now=now)
        elif user_id is not None:
            # Bearer-authenticated logout without the cookie: revoke all of
            # the user's active chains (defense in depth).
            rows = (
                (
                    await self.session.execute(
                        select(RefreshToken).where(
                            RefreshToken.user_id == user_id,
                            RefreshToken.status == RefreshTokenStatus.active,
                        )
                    )
                )
                .scalars()
                .all()
            )
            for r in rows:
                r.status = RefreshTokenStatus.revoked
                r.revoked_at = now
                r.revoked_reason = "logout"
        await self.audit.add(
            action="auth.logout",
            actor_type="user" if user_id else "system",
            actor_user_id=user_id,
            request_id=request_id,
            ip=ip,
        )
        await self.session.commit()

    # ------------------------------------------------------------- guest mint

    async def mint_guest(
        self,
        *,
        store_slug: str,
        ip: str | None,
        request_id: str | None,
    ) -> tuple[GuestIdentity, str, datetime]:
        """Mint a store-scoped guest identity (FR-IDN-03; IDENTITY_DESIGN §2).

        No OTP anywhere (D-6). The identity row is the long-lived customer
        handle (rolling expiry, revocable); the JWT is a short proof of
        holding it. TTL comes from store_settings.guest_token_ttl_minutes.
        """
        store = (
            await self.session.execute(
                select(Store).where(Store.slug == store_slug, Store.is_active.is_(True))
            )
        ).scalar_one_or_none()
        if store is None:
            raise NotFoundError("Unknown store.")  # 404, not 403 (BR-01)

        settings_row = await self.session.execute(
            select(StoreSetting).where(StoreSetting.store_id == store.id)
        )
        ttl = self.settings.guest_token_ttl_minutes
        settings_obj = settings_row.scalar_one_or_none()
        if settings_obj is not None:
            ttl = settings_obj.guest_token_ttl_minutes

        now = datetime.now(UTC)
        guest = GuestIdentity(
            id=uuid.uuid4(),
            store_id=store.id,
            created_at=now,
            expires_at=now + timedelta(minutes=ttl),
        )
        self.session.add(guest)
        await self.audit.add(
            action="auth.guest_minted",
            actor_type="system",
            organization_id=store.organization_id,
            store_id=store.id,
            target_type="guest_identity",
            target_id=guest.id,
            request_id=request_id,
            ip=ip,
        )
        await self.session.commit()

        token, exp = self.tokens.mint_guest_token(
            guest_identity_id=str(guest.id),
            store_id=str(store.id),
            ttl_minutes=ttl,
        )
        return guest, token, exp
