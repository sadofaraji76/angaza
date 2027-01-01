"""ANGAZA FastAPI application (M1 foundation).

Wiring order: settings (+secret guard) -> logging -> engine -> middleware
(request-id, access log, error envelope) -> routers under /api/v1 and root.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .api import (
    routes_admin,
    routes_auth,
    routes_cameras,
    routes_health,
    routes_sessions,
)
from .core.config import Settings, get_settings
from .core.errors import ErrorEnvelopeMiddleware
from .core.logging_mw import AccessLogMiddleware, RequestIdMiddleware, configure_logging
from .db.engine import dispose_engine, init_engine


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        init_engine(settings)
        yield
        await dispose_engine()

    app = FastAPI(
        title="ANGAZA API",
        version=__version__,
        description=(
            "See the Shelf. Order Live. — multi-tenant live-commerce SaaS "
            "(M1 backend foundation; docs v0.2.0)."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True)

    # Order matters: request-id first (state for logs/errors), envelope last
    # (catches downstream AppErrors).
    app.add_middleware(ErrorEnvelopeMiddleware)
    app.add_middleware(AccessLogMiddleware)
    app.add_middleware(RequestIdMiddleware)

    app.include_router(routes_health.router)  # /healthz, /readyz (root level)
    v1 = APIRouter(prefix="/api/v1")
    v1.include_router(routes_auth.router)
    v1.include_router(routes_admin.router)
    v1.include_router(routes_cameras.router)
    v1.include_router(routes_sessions.router_admin)
    v1.include_router(routes_sessions.router_shop)
    app.include_router(v1)

    # API_SPECIFICATION §2: malformed input -> 400 VALIDATION_ERROR (FastAPI's
    # default 422 is remapped to the canonical envelope).
    from fastapi.exceptions import RequestValidationError
    from fastapi.responses import JSONResponse

    @app.exception_handler(RequestValidationError)
    async def _validation_to_400(  # type: ignore[no-untyped-def]
        request: Request, exc: RequestValidationError
    ):
        fields = [
            {"field": ".".join(str(p) for p in e["loc"]), "issue": e["msg"]} for e in exc.errors()
        ]
        return JSONResponse(
            status_code=400,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Malformed input.",
                    "request_id": getattr(request.state, "request_id", ""),
                    "details": {"fields": fields},
                }
            },
        )

    return app


def get_app() -> FastAPI:
    """Uvicorn factory entry: `uvicorn angaza.main:get_app --factory`."""
    return create_app()


app = create_app()  # module-level instance for standard ASGI imports
@app.get("/")
async def root() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "angaza-api",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
