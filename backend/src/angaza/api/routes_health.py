"""Health endpoints (IMPLEMENTATION_PLAN M1 item 2): /healthz + /readyz.

/healthz — process liveness + app version (no dependencies touched).
/readyz  — readiness: real DB round-trip (SELECT 1) and Redis ping (dev
           service; failure is non-fatal for M1 readiness reporting).
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .. import __version__
from .deps import get_db

router = APIRouter(tags=["health"])


@router.get("/healthz")
async def healthz() -> dict[str, Any]:
    """Liveness: always cheap, no DB (kube convention)."""
    return {"status": "ok", "service": "angaza-backend", "version": __version__}


@router.get("/readyz")
async def readyz(db: Annotated[AsyncSession, Depends(get_db)]) -> dict[str, Any]:
    """Readiness: DB round-trip; Redis reported separately (M1: advisory)."""
    checks: dict[str, str] = {}
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "unavailable"
    # Redis: dev service only in M1 — nothing depends on it; report reachability
    # best-effort so the compose wiring is observable.
    try:
        import redis.asyncio as aioredis

        from .deps import get_settings_dep

        r = aioredis.from_url(get_settings_dep().redis_url, socket_connect_timeout=1)
        from collections.abc import Awaitable

        ping = r.ping()
        if isinstance(ping, Awaitable):
            ok = bool(await ping)
        else:  # sync client fallback typing
            ok = bool(ping)
        assert ok
        await r.aclose()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "unavailable (advisory only in M1)"
    status = "ok" if checks.get("database") == "ok" else "unavailable"
    return {"status": status, "checks": checks}
