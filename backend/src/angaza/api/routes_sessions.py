"""Stage 4A — live shopping sessions + queue endpoints."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.errors import ConflictError, NotFoundError
from ..db.models import (
    OrgUser,
    SessionQueue,
    ShoppingSession,
    Store,
    StoreUser,
)
from .deps import (
    GuestPrincipal,
    StaffPrincipal,
    get_db,
    guest_principal,
    require_permission,
)

router_admin = APIRouter(prefix="/admin", tags=["sessions"])
router_shop = APIRouter(prefix="/shop", tags=["shopping"])


class SessionCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    kind: str = Field("one_to_one", pattern="^(public|one_to_one)$")
    camera_id: uuid.UUID | None = None
    operator_user_id: uuid.UUID | None = None
    scheduled_start_at: datetime | None = None


class SessionUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    camera_id: uuid.UUID | None = None
    operator_user_id: uuid.UUID | None = None
    scheduled_start_at: datetime | None = None


def _session_dict(s: ShoppingSession) -> dict[str, Any]:
    return {
        "id": str(s.id),
        "store_id": str(s.store_id),
        "kind": s.kind,
        "status": s.status,
        "title": s.title,
        "camera_id": str(s.camera_id) if s.camera_id else None,
        "operator_user_id": (
            str(s.operator_user_id) if s.operator_user_id else None
        ),
        "scheduled_start_at": (
            s.scheduled_start_at.isoformat() if s.scheduled_start_at else None
        ),
        "started_at": s.started_at.isoformat() if s.started_at else None,
        "ended_at": s.ended_at.isoformat() if s.ended_at else None,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


def _queue_dict(q: SessionQueue) -> dict[str, Any]:
    return {
        "id": str(q.id),
        "session_id": str(q.session_id),
        "guest_identity_id": str(q.guest_identity_id),
        "status": q.status,
        "position": q.position,
        "joined_at": q.joined_at.isoformat() if q.joined_at else None,
        "invited_at": q.invited_at.isoformat() if q.invited_at else None,
        "closed_at": q.closed_at.isoformat() if q.closed_at else None,
    }


async def _has_store_scope(
    db: AsyncSession, principal: StaffPrincipal, store: Store
) -> bool:
    if principal.user.is_platform_admin:
        return True
    org_member = await db.scalar(
        select(OrgUser.id).where(
            OrgUser.organization_id == store.organization_id,
            OrgUser.user_id == principal.user.id,
            OrgUser.revoked_at.is_(None),
        )
    )
    if org_member is not None:
        return True
    return (
        await db.scalar(
            select(StoreUser.id).where(
                StoreUser.store_id == store.id,
                StoreUser.user_id == principal.user.id,
                StoreUser.revoked_at.is_(None),
            )
        )
    ) is not None


async def _load_store(
    db: AsyncSession, principal: StaffPrincipal, store_id: uuid.UUID
) -> Store:
    store = await db.get(Store, store_id)
    if store is None or not store.is_active:
        raise NotFoundError()
    if not await _has_store_scope(db, principal, store):
        raise NotFoundError()
    return store


async def _load_session_scoped(
    db: AsyncSession, principal: StaffPrincipal, session_id: uuid.UUID
) -> ShoppingSession:
    session = await db.get(ShoppingSession, session_id)
    if session is None:
        raise NotFoundError()
    store = await db.get(Store, session.store_id)
    if store is None or not await _has_store_scope(db, principal, store):
        raise NotFoundError()
    return session


@router_admin.post("/stores/{store_id}/sessions", status_code=201)
async def create_session(
    store_id: uuid.UUID,
    payload: SessionCreate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("sessions:schedule"))
    ],
) -> dict[str, Any]:
    await _load_store(db, principal, store_id)
    session = ShoppingSession(
        id=uuid.uuid4(),
        store_id=store_id,
        kind=payload.kind,
        status="scheduled",
        title=payload.title,
        camera_id=payload.camera_id,
        operator_user_id=payload.operator_user_id,
        scheduled_start_at=payload.scheduled_start_at,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return _session_dict(session)


@router_admin.get("/stores/{store_id}/sessions")
async def list_sessions(
    store_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("sessions:manage"))
    ],
) -> dict[str, Any]:
    await _load_store(db, principal, store_id)
    rows = (
        await db.scalars(
            select(ShoppingSession)
            .where(ShoppingSession.store_id == store_id)
            .order_by(ShoppingSession.created_at.desc())
        )
    ).all()
    return {
        "store_id": str(store_id),
        "sessions": [_session_dict(s) for s in rows],
    }


@router_admin.get("/sessions/{session_id}")
async def get_session(
    session_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("sessions:manage"))
    ],
) -> dict[str, Any]:
    session = await _load_session_scoped(db, principal, session_id)
    return _session_dict(session)


@router_admin.patch("/sessions/{session_id}")
async def update_session(
    session_id: uuid.UUID,
    payload: SessionUpdate,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("sessions:schedule"))
    ],
) -> dict[str, Any]:
    session = await _load_session_scoped(db, principal, session_id)
    if session.status != "scheduled":
        raise ConflictError(
            "SESSION_NOT_EDITABLE",
            f"Cannot update session in status {session.status}",
        )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(session, field, value)
    await db.commit()
    await db.refresh(session)
    return _session_dict(session)


@router_admin.post("/sessions/{session_id}/start")
async def start_session(
    session_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("sessions:manage"))
    ],
) -> dict[str, Any]:
    session = await _load_session_scoped(db, principal, session_id)
    if session.status != "scheduled":
        raise ConflictError(
            "SESSION_INVALID_TRANSITION",
            f"Cannot start session in status {session.status}",
        )
    session.status = "live"
    session.started_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(session)
    return _session_dict(session)


@router_admin.post("/sessions/{session_id}/end")
async def end_session(
    session_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("sessions:manage"))
    ],
) -> dict[str, Any]:
    session = await _load_session_scoped(db, principal, session_id)
    if session.status != "live":
        raise ConflictError(
            "SESSION_INVALID_TRANSITION",
            f"Cannot end session in status {session.status}",
        )
    session.status = "ended"
    session.ended_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(session)
    return _session_dict(session)


@router_admin.post("/sessions/{session_id}/cancel")
async def cancel_session(
    session_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("sessions:schedule"))
    ],
) -> dict[str, Any]:
    session = await _load_session_scoped(db, principal, session_id)
    if session.status not in ("scheduled", "live"):
        raise ConflictError(
            "SESSION_INVALID_TRANSITION",
            f"Cannot cancel session in status {session.status}",
        )
    session.status = "cancelled"
    session.ended_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(session)
    return _session_dict(session)


@router_shop.post("/sessions/{session_id}/join", status_code=201)
async def join_queue(
    session_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    guest: Annotated[GuestPrincipal, Depends(guest_principal)],
) -> dict[str, Any]:
    session = await db.get(ShoppingSession, session_id)
    if session is None or session.store_id != guest.store_id:
        raise NotFoundError()
    if session.status not in ("scheduled", "live"):
        raise ConflictError(
            "SESSION_NOT_JOINABLE", f"Session is {session.status}"
        )
    existing = await db.scalar(
        select(SessionQueue).where(
            SessionQueue.session_id == session_id,
            SessionQueue.guest_identity_id == guest.identity.id,
        )
    )
    if existing is not None:
        return _queue_dict(existing)
    count = await db.scalar(
        select(func.count())
        .select_from(SessionQueue)
        .where(
            SessionQueue.session_id == session_id,
            SessionQueue.status.in_(("waiting", "invited", "active")),
        )
    )
    position = (count or 0) + 1
    entry = SessionQueue(
        id=uuid.uuid4(),
        session_id=session_id,
        guest_identity_id=guest.identity.id,
        status="waiting",
        position=position,
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return _queue_dict(entry)


@router_shop.get("/sessions/{session_id}/queue-position")
async def queue_position(
    session_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    guest: Annotated[GuestPrincipal, Depends(guest_principal)],
) -> dict[str, Any]:
    entry = await db.scalar(
        select(SessionQueue).where(
            SessionQueue.session_id == session_id,
            SessionQueue.guest_identity_id == guest.identity.id,
        )
    )
    if entry is None:
        return {"in_queue": False}
    return {"in_queue": True, **_queue_dict(entry)}


@router_admin.post("/sessions/{session_id}/queue/invite-next")
async def invite_next(
    session_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("queue:manage"))
    ],
) -> dict[str, Any]:
    await _load_session_scoped(db, principal, session_id)
    entry = await db.scalar(
        select(SessionQueue)
        .where(
            SessionQueue.session_id == session_id,
            SessionQueue.status == "waiting",
        )
        .order_by(SessionQueue.position)
        .limit(1)
    )
    if entry is None:
        raise NotFoundError()
    entry.status = "invited"
    entry.invited_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(entry)
    return _queue_dict(entry)


@router_admin.post("/sessions/{session_id}/queue/{queue_id}/no-show")
async def queue_no_show(
    session_id: uuid.UUID,
    queue_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("queue:manage"))
    ],
) -> dict[str, Any]:
    await _load_session_scoped(db, principal, session_id)
    entry = await db.get(SessionQueue, queue_id)
    if entry is None or entry.session_id != session_id:
        raise NotFoundError()
    if entry.status != "invited":
        raise ConflictError(
            "QUEUE_INVALID_STATE",
            f"Cannot mark no-show in status {entry.status}",
        )
    entry.status = "no_show"
    entry.closed_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(entry)
    return _queue_dict(entry)


@router_admin.post("/sessions/{session_id}/queue/{queue_id}/close")
async def queue_close(
    session_id: uuid.UUID,
    queue_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[
        StaffPrincipal, Depends(require_permission("queue:manage"))
    ],
) -> dict[str, Any]:
    await _load_session_scoped(db, principal, session_id)
    entry = await db.get(SessionQueue, queue_id)
    if entry is None or entry.session_id != session_id:
        raise NotFoundError()
    if entry.status not in ("invited", "active"):
        raise ConflictError(
            "QUEUE_INVALID_STATE", f"Cannot close in status {entry.status}"
        )
    entry.status = "done"
    entry.closed_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(entry)
    return _queue_dict(entry)
