"""Health endpoints + error envelope + middleware (M1 item 2)."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestHealth:
    async def test_healthz(self, client: AsyncClient) -> None:
        r = await client.get("/healthz")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["service"] == "angaza-backend"
        assert body["version"] == "0.2.0"

    async def test_readyz_db_ok(self, client: AsyncClient) -> None:
        r = await client.get("/readyz")
        assert r.status_code == 200
        body = r.json()
        assert body["checks"]["database"] == "ok"

    async def test_request_id_header_present(self, client: AsyncClient) -> None:
        r = await client.get("/healthz")
        assert r.headers.get("x-request-id")

    async def test_404_envelope_shape(self, client: AsyncClient) -> None:
        r = await client.post("/api/v1/auth/customer-token", json={})
        assert r.status_code == 400
        err = r.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"
        assert err["request_id"]
