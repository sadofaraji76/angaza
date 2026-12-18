from __future__ import annotations

from uuid import UUID

from .base import CameraHealth, CameraSettings


class ProviderNotConfiguredError(RuntimeError):
    """Raised when hardware integration has not been configured."""


class HardwareCameraProvider:
    """Fail-closed placeholder until an approved hardware adapter is selected."""

    name = "hardware"

    def __init__(self, *, configured: bool = False) -> None:
        self.configured = configured

    def _require_configured(self) -> None:
        if not self.configured:
            raise ProviderNotConfiguredError(
                "Hardware camera provider is not configured."
            )

    async def health(self, camera_id: UUID) -> CameraHealth:
        self._require_configured()
        raise ProviderNotConfiguredError("No hardware adapter has been installed.")

    async def move(self, camera_id: UUID, settings: CameraSettings) -> dict[str, object]:
        self._require_configured()
        raise ProviderNotConfiguredError("No hardware adapter has been installed.")

    async def recall_preset(
        self, camera_id: UUID, preset_id: UUID, settings: CameraSettings
    ) -> dict[str, object]:
        self._require_configured()
        raise ProviderNotConfiguredError("No hardware adapter has been installed.")
