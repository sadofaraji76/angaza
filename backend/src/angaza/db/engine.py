"""Async engine + session management (IMPLEMENTATION_PLAN M1 item 3).

One engine per process; sessions join an ambient transaction and hand the
caller a TenantContext-bound session factory. Alembic uses the sync URL.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ..core.config import Settings
from .models import Base

_engine: AsyncEngine | None = None
_sessionmaker: async_sessionmaker[AsyncSession] | None = None


def create_engine(settings: Settings) -> AsyncEngine:
    """Build the async engine (pool pre-ping; app-side UUID generation)."""
    return create_async_engine(
        settings.database_url,
        echo=False,
        pool_pre_ping=True,
        connect_args={"timeout": 10},
    )


def init_engine(settings: Settings) -> async_sessionmaker[AsyncSession]:
    """Create and cache the global engine + sessionmaker."""
    global _engine, _sessionmaker
    if _sessionmaker is None:
        _engine = create_engine(settings)
        _sessionmaker = async_sessionmaker(_engine, expire_on_commit=False, autoflush=False)
    return _sessionmaker


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    if _sessionmaker is None:
        raise RuntimeError("engine not initialized (call init_engine first)")
    return _sessionmaker


async def dispose_engine() -> None:
    global _engine, _sessionmaker
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _sessionmaker = None


async def session_scope() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request, rollback on error."""
    maker = get_sessionmaker()
    async with maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


# Re-export for convenience.
Base = Base
