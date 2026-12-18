from __future__ import annotations

from uuid import UUID

from .base import CameraHealth, CameraSettings


class SimulatedCameraProvider:
    """Deterministic in-process provider for development and contract tests."""

    name = "simulated"

    def __init__(self) -> None:
        self._positions: dict[UUID, CameraSettings] = {}
        self._degraded: set[UUID] = set()
        self._down: set[UUID] = set()

    async def health(self, camera_id: UUID) -> CameraHealth:
        if camera_id in self._down:
            return CameraHealth("error", self.name, {"simulated": True, "available": False})
        status = "degraded" if camera_id in self._degraded else "online"
        return CameraHealth(status, self.name, {"simulated": True, "available": True})

    async def move(self, camera_id: UUID, settings: CameraSettings) -> dict[str, object]:
        if camera_id in self._down:
            raise RuntimeError("Simulated camera is unavailable.")
        self._positions[camera_id] = settings
        return {
            "camera_id": str(camera_id),
            "position": {
                "pan": settings.pan,
                "tilt": settings.tilt,
                "zoom": settings.zoom,
                "extras": settings.extras or {},
            },
            "provider": self.name,
        }

    async def recall_preset(
        self, camera_id: UUID, preset_id: UUID, settings: CameraSettings
    ) -> dict[str, object]:
        result = await self.move(camera_id, settings)
        return {**result, "preset_id": str(preset_id), "recalled": True}

    def set_degraded(self, camera_id: UUID, degraded: bool = True) -> None:
        if degraded:
            self._degraded.add(camera_id)
        else:
            self._degraded.discard(camera_id)

    def set_down(self, camera_id: UUID, down: bool = True) -> None:
        if down:
            self._down.add(camera_id)
        else:
            self._down.discard(camera_id)

    def current_position(self, camera_id: UUID) -> CameraSettings | None:
        return self._positions.get(camera_id)
