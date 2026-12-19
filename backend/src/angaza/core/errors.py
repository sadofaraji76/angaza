"""Central error model: RFC-7807-style envelope (API_SPECIFICATION.md §2).

Every error response carries code/message/request_id (+details); tenant
cross-access raises 404 NOT_FOUND, never 403 (BR-01, ADR-002).
"""

from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .ids import uuid7


class AppError(Exception):
    """Base for typed application errors -> error envelope."""

    def __init__(
        self,
        *,
        status: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


class AuthRequiredError(AppError):
    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(status=401, code="AUTH_REQUIRED", message=message)


class AuthTokenExpiredError(AppError):
    def __init__(self, message: str = "Token expired.") -> None:
        super().__init__(status=401, code="AUTH_TOKEN_EXPIRED", message=message)


class AuthReuseDetectedError(AppError):
    def __init__(self, message: str = "Refresh token reuse detected; chain revoked.") -> None:
        super().__init__(status=401, code="AUTH_REUSE_DETECTED", message=message)


class PermissionDeniedError(AppError):
    def __init__(self, permission: str | None = None) -> None:
        msg = "Permission denied."
        if permission:
            msg = f"Permission denied: missing '{permission}'."
        super().__init__(status=403, code="PERMISSION_DENIED", message=msg)


class NotFoundError(AppError):
    """Unknown resource OR cross-tenant access (BR-01: same shape, no leak)."""

    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(status=404, code="NOT_FOUND", message=message)


class ConflictError(AppError):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(status=409, code=code, message=message, details=details)


class ServiceUnavailableError(AppError):
    'A required provider service is not configured or unavailable.'

    def __init__(
        self,
        code: str = 'SERVICE_UNAVAILABLE',
        message: str = 'The requested service is not currently available.',
    ) -> None:
        super().__init__(status=503, code=code, message=message)


class RateLimitedError(AppError):
    def __init__(self, retry_after: int) -> None:
        super().__init__(
            status=429,
            code="RATE_LIMITED",
            message="Rate limit exceeded.",
            details={"retry_after": retry_after},
        )
        self.retry_after = retry_after


def error_body(
    *,
    code: str,
    message: str,
    request_id: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the canonical error envelope (API_SPECIFICATION.md §2)."""
    body: dict[str, Any] = {
        "error": {
            "code": code,
            "message": message,
            "request_id": request_id,
        }
    }
    if details:
        body["error"]["details"] = details
    return body


class ErrorEnvelopeMiddleware(BaseHTTPMiddleware):
    """Catch AppError / validation failures and emit the envelope with the
    request-scoped request id."""

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        request_id = request.state.request_id
        try:
            return await call_next(request)
        except AppError as exc:
            return JSONResponse(
                status_code=exc.status,
                content=error_body(
                    code=exc.code,
                    message=exc.message,
                    request_id=request_id,
                    details=exc.details,
                ),
                headers=getattr(exc, "headers", None) or {},
            )
        except RequestValidationError as exc:
            fields = [
                {"field": ".".join(str(p) for p in e["loc"]), "issue": e["msg"]}
                for e in exc.errors()
            ]
            return JSONResponse(
                status_code=400,
                content=error_body(
                    code="VALIDATION_ERROR",
                    message="Malformed input.",
                    request_id=request_id,
                    details={"fields": fields},
                ),
            )


def new_request_id() -> str:
    """Request id: a fresh UUIDv7 per request (logged + returned in errors)."""
    return str(uuid7())
