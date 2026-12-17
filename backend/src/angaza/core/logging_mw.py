"""Request-id + structured logging middleware (IMPLEMENTATION_PLAN M1 item 2).

Every request gets a UUIDv7 request id; response header X-Request-ID echoes
it; audit rows and error envelopes reference the same id.
"""

from __future__ import annotations

import logging
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from .errors import new_request_id

logger = logging.getLogger("angaza.request")


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        rid = new_request_id()
        request.state.request_id = rid
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response


class AccessLogMiddleware(BaseHTTPMiddleware):
    """Minimal structured access log (JSON via formatter configured in main)."""

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        import time

        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        record: dict[str, Any] = {
            "event": "http.access",
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": round(elapsed_ms, 2),
            "request_id": getattr(request.state, "request_id", None),
        }
        if response.status_code >= 500:
            logger.error("access %s", record)
        else:
            logger.info("access %s", record)
        return response


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
