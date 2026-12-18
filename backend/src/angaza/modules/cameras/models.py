from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from angaza.db.models import Base


class Camera(Base):
    __tablename__ = "cameras"
    __table_args__ = (
        UniqueConstraint("store_id", "name", name="uq_camera_store_name"),
        CheckConstraint(
            "status IN ('online', 'offline', 'connecting', 'error')",
            name="ck_camera_status",
        ),
        CheckConstraint(
            "provider_type IN ('simulated', 'hardware')",
            name="ck_camera_provider_type",
        ),
        Index("ix_cameras_store_id", "store_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    store_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="simulated"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="offline"
    )
    stream_url: Mapped[str | None] = mapped_column(String(1000))
    provider_camera_id: Mapped[str | None] = mapped_column(String(255))
    camera_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class CameraPreset(Base):
    __tablename__ = "camera_presets"
    __table_args__ = (
        UniqueConstraint("camera_id", "name", name="uq_camera_preset_camera_name"),
        Index("ix_camera_presets_camera_id", "camera_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    camera_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cameras.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    settings: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
