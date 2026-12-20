"""T-S1B-01..10 — Staff invitations (Stage 1B)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.db.models import StaffInvitation, StoreUser, User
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


async def _org_manager_headers(
    client: AsyncClient, factory: Factory, email: str, org_name: str = "TenantA"
):
    org = await factory.org(org_name)
    user = await factory.user(email)
    await factory.org_membership(org, user, "org_manager")
    await factory.commit()
    headers = await _staff_headers(client, factory, email)
    return headers, org


@pytest.mark.asyncio
class TestInvitationCreate:
    async def test_create_invitation_success(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1B-01: create invitation — raw token returned once, hash stored."""
        headers, org = await _org_manager_headers(client, factory, "inv01@tenant-a.test")
        store = await factory.store(org, "Inv Store", "INV00001")
        await factory.commit()

        r = await client.post(
            "/api/v1/admin/invitations",
            headers=headers,
            json={
                "invitee_email": "Invitee@Example.com",
                "role_code": "store_admin",
                "store_id": str(store.id),
            },
        )
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["token"]
        assert body["invitee_email"] == "invitee@example.com"

        inv = await db.get(StaffInvitation, uuid.UUID(body["id"]))
        assert inv is not None
        assert inv.token_hash != body["token"].encode()

    async def test_create_invitation_unauth(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1B-02: missing auth → 401."""
        r = await client.post(
            "/api/v1/admin/invitations",
            json={"invitee_email": "x@y.test", "role_code": "store_admin"},
        )
        assert r.status_code == 401

    async def test_create_invitation_forbidden(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1B-03: no users:manage → 403."""
        await factory.user("noperm-inv@tenant-a.test")
        await factory.commit()
        headers = await _staff_headers(client, factory, "noperm-inv@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/invitations",
            headers=headers,
            json={"invitee_email": "x@y.test", "role_code": "store_admin"},
        )
        assert r.status_code == 403


@pytest.mark.asyncio
class TestInvitationListAndRevoke:
    async def test_list_invitations_org_scoped(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1B-04: list invitations org-scoped (cross-tenant isolated)."""
        headers_a, _org_a = await _org_manager_headers(
            client, factory, "inv04a@tenant-a.test"
        )
        headers_b, _org_b = await _org_manager_headers(
            client, factory, "inv04b@tenant-b.test", "TenantB"
        )

        r1 = await client.post(
            "/api/v1/admin/invitations",
            headers=headers_a,
            json={"invitee_email": "one@a.test", "role_code": "org_manager"},
        )
        assert r1.status_code == 201

        list_a = await client.get("/api/v1/admin/invitations", headers=headers_a)
        assert list_a.status_code == 200
        assert any(i["invitee_email"] == "one@a.test" for i in list_a.json()["invitations"])

        list_b = await client.get("/api/v1/admin/invitations", headers=headers_b)
        assert list_b.status_code == 200
        assert all(i["invitee_email"] != "one@a.test" for i in list_b.json()["invitations"])

    async def test_revoke_invitation(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1B-05: revoke sets revoked_at."""
        headers, _ = await _org_manager_headers(client, factory, "inv05@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/invitations",
            headers=headers,
            json={"invitee_email": "revoke@a.test", "role_code": "org_manager"},
        )
        inv_id = r.json()["id"]
        rd = await client.delete(f"/api/v1/admin/invitations/{inv_id}", headers=headers)
        assert rd.status_code == 204
        inv = await db.get(StaffInvitation, uuid.UUID(inv_id))
        assert inv.revoked_at is not None


@pytest.mark.asyncio
class TestInvitationAccept:
    async def test_accept_invitation_store_scope(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1B-06: accept creates StoreUser."""
        headers, org = await _org_manager_headers(client, factory, "inv06@tenant-a.test")
        store = await factory.store(org, "Accept Store", "ACC00001")
        await factory.commit()

        r = await client.post(
            "/api/v1/admin/invitations",
            headers=headers,
            json={
                "invitee_email": "newstaff@a.test",
                "role_code": "store_admin",
                "store_id": str(store.id),
            },
        )
        token = r.json()["token"]

        new_headers = await _staff_headers(client, factory, "newstaff@a.test")
        ra = await client.post(
            "/api/v1/admin/invitations/accept",
            headers=new_headers,
            json={"token": token},
        )
        assert ra.status_code == 200, ra.text

        user = (await db.execute(select(User).where(User.email == "newstaff@a.test"))).scalar_one()
        membership = (
            await db.execute(
                select(StoreUser).where(
                    StoreUser.store_id == store.id,
                    StoreUser.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        assert membership is not None

    async def test_accept_invalid_token(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-S1B-07: invalid token → 404."""
        await factory.user("inv07@a.test")
        await factory.commit()
        headers = await _staff_headers(client, factory, "inv07@a.test")
        r = await client.post(
            "/api/v1/admin/invitations/accept",
            headers=headers,
            json={"token": "nonexistent-token-value-123456"},
        )
        assert r.status_code == 404

    async def test_accept_expired_token(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1B-08: expired → 409."""
        headers, _org = await _org_manager_headers(client, factory, "inv08@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/invitations",
            headers=headers,
            json={"invitee_email": "exp@a.test", "role_code": "org_manager"},
        )
        inv_id = uuid.UUID(r.json()["id"])
        token = r.json()["token"]
        inv = await db.get(StaffInvitation, inv_id)
        inv.expires_at = datetime.now(UTC) - timedelta(hours=1)
        await db.commit()

        new_headers = await _staff_headers(client, factory, "exp@a.test")
        ra = await client.post(
            "/api/v1/admin/invitations/accept",
            headers=new_headers,
            json={"token": token},
        )
        assert ra.status_code == 409

    async def test_accept_replay(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1B-09: replay after accepted → 409."""
        headers, _org = await _org_manager_headers(client, factory, "inv09@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/invitations",
            headers=headers,
            json={"invitee_email": "rep@a.test", "role_code": "org_manager"},
        )
        token = r.json()["token"]
        new_headers = await _staff_headers(client, factory, "rep@a.test")

        r1 = await client.post(
            "/api/v1/admin/invitations/accept",
            headers=new_headers,
            json={"token": token},
        )
        assert r1.status_code == 200
        r2 = await client.post(
            "/api/v1/admin/invitations/accept",
            headers=new_headers,
            json={"token": token},
        )
        assert r2.status_code == 409

    async def test_accept_revoked_token(
        self, client: AsyncClient, db: Any, factory: Factory
    ) -> None:
        """T-S1B-10: revoked → 409."""
        headers, _ = await _org_manager_headers(client, factory, "inv10@tenant-a.test")
        r = await client.post(
            "/api/v1/admin/invitations",
            headers=headers,
            json={"invitee_email": "rev10@a.test", "role_code": "org_manager"},
        )
        inv_id = r.json()["id"]
        token = r.json()["token"]
        await client.delete(f"/api/v1/admin/invitations/{inv_id}", headers=headers)

        new_headers = await _staff_headers(client, factory, "rev10@a.test")
        ra = await client.post(
            "/api/v1/admin/invitations/accept",
            headers=new_headers,
            json={"token": token},
        )
        assert ra.status_code == 409
