from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class CameraSettings:
    pan: float = 0.0
    tilt: float = 0.0
    zoom: float = 1.0
    extras: dict[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class CameraHealth:
    status: str
    provider: str
    details: dict[str, Any]


class CameraProvider(Protocol):
    """Provider contract; implementations must never expose credentials."""

    async def health(self, camera_id: UUID) -> CameraHealth: ...
    async def move(self, camera_id: UUID, settings: CameraSettings) -> dict[str, Any]: ...
    async def recall_preset(
        self, camera_id: UUID, preset_id: UUID, settings: CameraSettings
    ) -> dict[str, Any]: ...
