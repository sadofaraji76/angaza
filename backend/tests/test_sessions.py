"""T-LSS-01..05 + T-QUE-01..04 — sessions lifecycle + queue (Stage 4A)."""

from __future__ import annotations

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from angaza.db.models import User
from tests.conftest import Factory

PASSWORD = "correct-horse-battery"


async def _staff_headers(
    client: AsyncClient, factory: Factory, email: str
) -> dict[str, str]:
    existing = (
        await factory.session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if existing is None:
        await factory.user(email)
    await factory.commit()
    r = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def _store_admin_and_store(
    client: AsyncClient, factory: Factory, email: str, code: str
):
    org = await factory.org("TenantA")
    store = await factory.store(org, "Session Store", code)
    user = await factory.user(email)
    await factory.store_membership(store, user, "store_admin")
    await factory.commit()
    headers = await _staff_headers(client, factory, email)
    return headers, store


async def _operator_headers(
    client: AsyncClient, factory: Factory, email: str, store: Any
) -> dict[str, str]:
    user = await factory.user(email)
    await factory.store_membership(store, user, "operator")
    await factory.commit()
    return await _staff_headers(client, factory, email)


async def _guest_headers(client: AsyncClient, store: Any) -> dict[str, str]:
    r = await client.post(
        "/api/v1/auth/customer-token", json={"store_slug": store.slug}
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['guest_token']}"}


@pytest.mark.asyncio
class TestSessionLifecycle:
    async def test_create_session(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-LSS-01: store_admin schedules session → status scheduled."""
        headers, store = await _store_admin_and_store(
            client, factory, "sess01@tenant-a.test", "SES00001"
        )
        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/sessions",
            headers=headers,
            json={"title": "Duka la Leo", "kind": "public"},
        )
        assert r.status_code == 201, r.text
        assert r.json()["status"] == "scheduled"
        assert r.json()["kind"] == "public"

    async def test_start_and_end(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-LSS-02: start → live; end → ended."""
        headers, store = await _store_admin_and_store(
            client, factory, "sess02@tenant-a.test", "SES00002"
        )
        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/sessions",
            headers=headers,
            json={"title": "Session 2"},
        )
        sid = r.json()["id"]

        rs = await client.post(
            f"/api/v1/admin/sessions/{sid}/start", headers=headers
        )
        assert rs.status_code == 200
        assert rs.json()["status"] == "live"

        re = await client.post(
            f"/api/v1/admin/sessions/{sid}/end", headers=headers
        )
        assert re.status_code == 200
        assert re.json()["status"] == "ended"

    async def test_invalid_transition(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-LSS-03: end without start → 409."""
        headers, store = await _store_admin_and_store(
            client, factory, "sess03@tenant-a.test", "SES00003"
        )
        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/sessions",
            headers=headers,
            json={"title": "Session 3"},
        )
        sid = r.json()["id"]
        re = await client.post(
            f"/api/v1/admin/sessions/{sid}/end", headers=headers
        )
        assert re.status_code == 409

    async def test_list_sessions(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-LSS-04: list sessions per store."""
        headers, store = await _store_admin_and_store(
            client, factory, "sess04@tenant-a.test", "SES00004"
        )
        for i in range(2):
            await client.post(
                f"/api/v1/admin/stores/{store.id}/sessions",
                headers=headers,
                json={"title": f"S {i}"},
            )
        rl = await client.get(
            f"/api/v1/admin/stores/{store.id}/sessions", headers=headers
        )
        assert rl.status_code == 200
        assert len(rl.json()["sessions"]) == 2

    async def test_cross_tenant_404(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-LSS-05: store_admin A cannot access session B → 404."""
        headers_a, _sa = await _store_admin_and_store(
            client, factory, "sess05a@tenant-a.test", "SES00005"
        )
        headers_b, store_b = await _store_admin_and_store(
            client, factory, "sess05b@tenant-b.test", "SES00006"
        )
        r = await client.post(
            f"/api/v1/admin/stores/{store_b.id}/sessions",
            headers=headers_b,
            json={"title": "B Session"},
        )
        sid = r.json()["id"]
        rg = await client.get(
            f"/api/v1/admin/sessions/{sid}", headers=headers_a
        )
        assert rg.status_code == 404


@pytest.mark.asyncio
class TestQueue:
    async def test_join_queue_and_position(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-QUE-01: guest joins queue → position 1; position endpoint ok."""
        headers, store = await _store_admin_and_store(
            client, factory, "que01@tenant-a.test", "QUE00001"
        )
        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/sessions",
            headers=headers,
            json={"title": "Q1"},
        )
        sid = r.json()["id"]
        g = await _guest_headers(client, store)
        rj = await client.post(
            f"/api/v1/shop/sessions/{sid}/join", headers=g
        )
        assert rj.status_code == 201, rj.text
        assert rj.json()["position"] == 1
        assert rj.json()["status"] == "waiting"

        rp = await client.get(
            f"/api/v1/shop/sessions/{sid}/queue-position", headers=g
        )
        assert rp.status_code == 200
        assert rp.json()["in_queue"] is True

    async def test_two_guests_positions(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-QUE-02: two guests get positions 1 and 2."""
        headers, store = await _store_admin_and_store(
            client, factory, "que02@tenant-a.test", "QUE00002"
        )
        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/sessions",
            headers=headers,
            json={"title": "Q2"},
        )
        sid = r.json()["id"]

        g1 = await _guest_headers(client, store)
        g2 = await _guest_headers(client, store)
        r1 = await client.post(
            f"/api/v1/shop/sessions/{sid}/join", headers=g1
        )
        r2 = await client.post(
            f"/api/v1/shop/sessions/{sid}/join", headers=g2
        )
        assert r1.json()["position"] == 1, r1.text
        assert r2.json()["position"] == 2, r2.text

    async def test_invite_next(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-QUE-03: operator invite-next → first invited."""
        headers, store = await _store_admin_and_store(
            client, factory, "que03@tenant-a.test", "QUE00003"
        )
        op_headers = await _operator_headers(
            client, factory, "que03-op@tenant-a.test", store
        )
        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/sessions",
            headers=headers,
            json={"title": "Q3"},
        )
        sid = r.json()["id"]

        g1 = await _guest_headers(client, store)
        g2 = await _guest_headers(client, store)
        await client.post(
            f"/api/v1/shop/sessions/{sid}/join", headers=g1
        )
        await client.post(
            f"/api/v1/shop/sessions/{sid}/join", headers=g2
        )

        ri = await client.post(
            f"/api/v1/admin/sessions/{sid}/queue/invite-next",
            headers=op_headers,
        )
        assert ri.status_code == 200, ri.text
        assert ri.json()["position"] == 1
        assert ri.json()["status"] == "invited"

    async def test_no_show(
        self, client: AsyncClient, factory: Factory
    ) -> None:
        """T-QUE-04: invited guest no-show → status no_show."""
        headers, store = await _store_admin_and_store(
            client, factory, "que04@tenant-a.test", "QUE00004"
        )
        op_headers = await _operator_headers(
            client, factory, "que04-op@tenant-a.test", store
        )
        r = await client.post(
            f"/api/v1/admin/stores/{store.id}/sessions",
            headers=headers,
            json={"title": "Q4"},
        )
        sid = r.json()["id"]
        g = await _guest_headers(client, store)
        await client.post(
            f"/api/v1/shop/sessions/{sid}/join", headers=g
        )
        ri = await client.post(
            f"/api/v1/admin/sessions/{sid}/queue/invite-next",
            headers=op_headers,
        )
        qid = ri.json()["id"]
        rn = await client.post(
            f"/api/v1/admin/sessions/{sid}/queue/{qid}/no-show",
            headers=op_headers,
        )
        assert rn.status_code == 200, rn.text
        assert rn.json()["status"] == "no_show"
