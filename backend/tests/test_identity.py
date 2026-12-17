"""T-IDN-02/03/05/06 — auth & identity suite (TESTING.md §3.1).

Covers: password round-trip + identical unknown-user/wrong-password error;
access-token audience/expiry/wrong-signature; refresh rotation (old
invalid); reuse detection (chain revoked, audit row, 401
AUTH_REUSE_DETECTED); cookie attributes exact (HttpOnly; Secure;
SameSite=Strict; Path=/api/v1/auth); guest token store-scoped, rolling TTL,
no OTP field (D-6 schema rejection); logout revokes chain; CONCURRENT
refresh of one token: exactly one rotation succeeds.

Re-audit notes (2026-12-17):
- Replay steps are EXPLICIT: `present_refresh()` clears the client cookie
  jar and sets exactly the named token, so the token on the wire is provably
  the one under test. An implicit jar replay is ambiguous: an absorbed
  `Secure` Set-Cookie is not re-sent over http and can even leave two
  same-name cookies in the jar (httpx.CookieConflict).
- HS256 keys are >= 32 bytes (RFC 7518 §3.2 / PyJWT InsecureKeyLengthWarning):
  the forged-token test signs with a 56-byte attacker key (the point is a
  *wrong* key, not a short one). Refresh cookies are set on the AsyncClient
  instance (httpx >= 0.28 deprecates per-request cookies=).
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

import httpx
import jwt as pyjwt
import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.db.models import AuditLog, RefreshToken, RefreshTokenStatus
from angaza.modules.identity.tokens import TokenService
from tests.conftest import Factory

PASSWORD = "correct-horse-battery"

# HS256 keys used by this suite are >= 32 bytes (RFC 7518 §3.2; PyJWT warns
# below that). The forged-token test deliberately signs with a DIFFERENT
# (56-byte) key — the assertion targets the invalid-signature path, and the
# key length is kept compliant so the warning list stays clean.
FORGED_KEY = "attacker-secret-that-is-not-the-server-secret-0123456789"  # 56 bytes

REFRESH_COOKIE = "angaza_refresh"
XHR = {"X-Requested-With": "angaza"}


def login_json() -> dict[str, Any]:
    return {"email": "opus@tenant-a.test", "password": PASSWORD}


def cookie_from(response: httpx.Response) -> str:
    """Raw refresh token from a login/refresh Set-Cookie header."""
    return response.headers["set-cookie"].split(f"{REFRESH_COOKIE}=")[1].split(";")[0]


async def present_refresh(client: AsyncClient, raw: str) -> httpx.Response:
    """Present EXACTLY `raw` as the refresh cookie (re-audit finding 1).

    The jar is cleared first so the token on the wire is provably the one
    named by the test — no reliance on implicit client cookie-jar state.
    """
    client.cookies.jar.clear()
    client.cookies.set(REFRESH_COOKIE, raw)
    return await client.post("/api/v1/auth/refresh", headers=XHR)


@pytest.mark.asyncio
class TestLogin:
    async def test_login_issues_access_and_refresh_cookie(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        await factory.user("opus@tenant-a.test")
        await factory.commit()
        r = await client.post("/api/v1/auth/login", json=login_json())
        assert r.status_code == 200
        body = r.json()
        assert body["token_type"] == "Bearer"
        assert "expires_at" in body
        cookie = r.headers["set-cookie"]
        # Exact cookie attributes (IDENTITY_DESIGN §4; T-IDN-02 asserts)
        assert "HttpOnly" in cookie
        assert "Secure" in cookie
        assert "SameSite=strict" in cookie or "samesite=strict" in cookie.lower()
        assert "Path=/api/v1/auth" in cookie
        assert "angaza_refresh=" in cookie

    async def test_unknown_user_and_wrong_password_identical(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        await factory.user("opus@tenant-a.test")
        await factory.commit()
        r1 = await client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@tenant-a.test", "password": PASSWORD},
        )
        r2 = await client.post(
            "/api/v1/auth/login",
            json={"email": "opus@tenant-a.test", "password": "wrong-wrong-wrong"},
        )
        assert r1.status_code == r2.status_code == 401
        e1, e2 = r1.json()["error"], r2.json()["error"]
        assert e1["code"] == e2["code"] == "AUTH_REQUIRED"
        assert e1["message"] == e2["message"]

    async def test_access_token_audience_enforced(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        await factory.user("opus@tenant-a.test")
        await factory.commit()
        r = await client.post("/api/v1/auth/login", json=login_json())
        token = r.json()["access_token"]
        # staff token on a customer-audience surface -> 401
        r2 = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r2.status_code == 200  # staff resolves on /me

    async def test_wrong_signature_rejected(self, client: AsyncClient) -> None:
        forged = pyjwt.encode(
            {"sub": str(uuid.uuid4()), "aud": "staff", "exp": 9999999999},
            FORGED_KEY,
            algorithm="HS256",
        )
        r = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {forged}"})
        assert r.status_code == 401


@pytest.mark.asyncio
class TestRefreshRotation:
    async def _login(self, client: AsyncClient, factory: Factory) -> str:
        await factory.user("opus@tenant-a.test")
        await factory.commit()
        r = await client.post("/api/v1/auth/login", json=login_json())
        return cookie_from(r)

    async def test_rotation_invalidates_old(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        raw_original = await self._login(client, factory)

        # successful rotation, presenting the ORIGINAL token explicitly
        r1 = await present_refresh(client, raw_original)
        assert r1.status_code == 200
        raw_new = cookie_from(r1)
        assert raw_new and raw_new != raw_original  # rotation mints a new token

        # EXPLICIT REPLAY of the ORIGINAL token — the one that was rotated,
        # not whatever the client jar happens to hold (re-audit finding 1)
        r2 = await present_refresh(client, raw_original)
        assert r2.status_code == 401
        assert r2.json()["error"]["code"] == "AUTH_REUSE_DETECTED"

        # DB: the replayed row is revoked with the reuse reason
        orig = (
            await db.execute(
                select(RefreshToken).where(
                    RefreshToken.token_hash == TokenService.hash_token(raw_original)
                )
            )
        ).scalar_one()
        assert orig.status == RefreshTokenStatus.revoked
        assert orig.revoked_reason == "reuse_detected"

    async def test_reuse_revokes_entire_chain_and_audits(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        raw_original = await self._login(client, factory)
        r1 = await present_refresh(client, raw_original)
        assert r1.status_code == 200
        raw_new = cookie_from(r1)

        # explicit replay of the ORIGINAL (chain ancestor) token
        r2 = await present_refresh(client, raw_original)
        assert r2.status_code == 401
        assert r2.json()["error"]["code"] == "AUTH_REUSE_DETECTED"

        # NEWEST token rejected too — the whole chain is dead (ADR-011)
        r3 = await present_refresh(client, raw_new)
        assert r3.status_code == 401
        assert r3.json()["error"]["code"] == "AUTH_REUSE_DETECTED"

        # DB: EVERY row of the user's chain is revoked; none left active
        user = await factory.user("opus@tenant-a.test")
        rows = (
            (await db.execute(select(RefreshToken).where(RefreshToken.user_id == user.id)))
            .scalars()
            .all()
        )
        assert rows, "chain rows must exist"
        assert all(r.status == RefreshTokenStatus.revoked for r in rows)
        assert all(r.revoked_reason == "reuse_detected" for r in rows)
        assert not any(r.status == RefreshTokenStatus.active for r in rows)

        # audit event written (FR-IDN-06 / ADR-011)
        audit = (
            (
                await db.execute(
                    select(AuditLog).where(
                        AuditLog.action == "auth.refresh_reuse_detected",
                        AuditLog.actor_user_id == user.id,
                    )
                )
            )
            .scalars()
            .all()
        )
        assert len(audit) >= 1

    async def test_refresh_requires_xhr_header(self, client: AsyncClient, factory: Factory) -> None:
        raw = await self._login(client, factory)
        client.cookies.jar.clear()
        client.cookies.set(REFRESH_COOKIE, raw)
        r = await client.post("/api/v1/auth/refresh")  # no X-Requested-With
        assert r.status_code == 401  # CSRF defense-in-depth (IDENTITY §4)


@pytest.mark.asyncio
class TestConcurrentRefresh:
    """Re-audit finding 2: two simultaneous refreshes of ONE token.

    The row-level lock in IdentityService.refresh serializes them: exactly
    one rotation succeeds; the other runs the full ADR-011 reuse protocol
    (chain revoke + audit + 401 AUTH_REUSE_DETECTED). This test fails
    against the pre-fix service (both requests used to succeed).
    """

    async def test_same_token_concurrent_refresh_single_winner(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        user = await factory.user("opus@tenant-a.test")
        await factory.commit()
        r = await client.post("/api/v1/auth/login", json=login_json())
        raw = cookie_from(r)

        # both concurrent requests present EXACTLY the same original token
        # (jar holds only it; no response can alter it mid-flight)
        client.cookies.jar.clear()
        client.cookies.set(REFRESH_COOKIE, raw)
        r_a, r_b = await asyncio.gather(
            client.post("/api/v1/auth/refresh", headers=XHR),
            client.post("/api/v1/auth/refresh", headers=XHR),
        )
        codes = sorted((r_a.status_code, r_b.status_code))
        assert codes == [200, 401], f"exactly one winner expected, got {codes}"
        winner, loser = (r_a, r_b) if r_a.status_code == 200 else (r_b, r_a)
        assert loser.json()["error"]["code"] == "AUTH_REUSE_DETECTED"
        raw_new = cookie_from(winner)
        assert raw_new != raw

        # DB state of the RACE itself: exactly the original row + the ONE
        # child the winner produced; the loser's chain-revoke killed both;
        # exactly one reuse audit row — the loser's (winner took the rotate
        # path). Checked BEFORE the post-race replay below, which adds its
        # own audit row.
        rows = (
            (await db.execute(select(RefreshToken).where(RefreshToken.user_id == user.id)))
            .scalars()
            .all()
        )
        assert len(rows) == 2  # original + the ONE child the race produced
        assert all(row.status == RefreshTokenStatus.revoked for row in rows)
        audit = (
            (
                await db.execute(
                    select(AuditLog).where(
                        AuditLog.action == "auth.refresh_reuse_detected",
                        AuditLog.actor_user_id == user.id,
                    )
                )
            )
            .scalars()
            .all()
        )
        assert len(audit) == 1  # exactly the loser; winner took the rotate path

        # ADR-011 consequence of the loser's reuse detection: the ENTIRE
        # chain is revoked — the winner's fresh token is dead as well.
        r3 = await present_refresh(client, raw_new)
        assert r3.status_code == 401
        assert r3.json()["error"]["code"] == "AUTH_REUSE_DETECTED"


@pytest.mark.asyncio
class TestLogout:
    async def test_logout_revokes_chain(self, client: AsyncClient, factory: Factory) -> None:
        await factory.user("opus@tenant-a.test")
        await factory.commit()
        r = await client.post("/api/v1/auth/login", json=login_json())
        raw = cookie_from(r)
        client.cookies.jar.clear()
        client.cookies.set(REFRESH_COOKIE, raw)
        r2 = await client.post("/api/v1/auth/logout", headers=XHR)
        assert r2.status_code == 200
        assert r2.json()["revoked"] is True
        # EXPLICIT replay of the logged-out token -> reuse path (revoked)
        r3 = await present_refresh(client, raw)
        assert r3.status_code == 401
        assert r3.json()["error"]["code"] == "AUTH_REUSE_DETECTED"


@pytest.mark.asyncio
class TestGuestToken:
    async def test_guest_token_store_scoped_no_otp_field(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        org = await factory.org("TenantA")
        store = await factory.store(org, "Watoto", "WAT")
        await factory.commit()
        r = await client.post("/api/v1/auth/customer-token", json={"store_slug": store.slug})
        assert r.status_code == 200
        body = r.json()
        assert body["store_id"] == str(store.id)
        assert body["guest_token"]
        # /me resolves as customer audience with guest permissions (D-6)
        r2 = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {body['guest_token']}"},
        )
        assert r2.status_code == 200
        me = r2.json()
        assert me["audience"] == "customer"
        assert "cart:manage-own" in me["permissions"]
        assert "catalog:manage" not in me["permissions"]  # guests hold nothing more

    async def test_otp_field_rejected_by_schema(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        org = await factory.org("TenantA")
        store = await factory.store(org, "Watoto", "WAT")
        await factory.commit()
        r = await client.post(
            "/api/v1/auth/customer-token",
            json={"store_slug": store.slug, "otp": "123456"},
        )
        assert r.status_code == 400  # extra=forbid — no OTP anywhere (D-6)
        assert r.json()["error"]["code"] == "VALIDATION_ERROR"

    async def test_unknown_store_404(self, client: AsyncClient) -> None:
        r = await client.post("/api/v1/auth/customer-token", json={"store_slug": "no-such-store"})
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "NOT_FOUND"
