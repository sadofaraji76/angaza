"""Provider-backed camera operations, independent of session/API routing."""

from __future__ import annotations

import math
from typing import Any
from uuid import UUID

from .models import Camera, CameraPreset
from .providers.base import CameraHealth, CameraProvider, CameraSettings
from .providers.factory import get_camera_provider


_SENSITIVE_KEY_PARTS = (
    "password", "passwd", "secret", "token", "credential", "authorization",
    "api_key", "apikey", "private_key", "stream_url", "username",
)


def _reject_sensitive_keys(value: Any, path: str = "settings") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower().replace("-", "_")
            if any(part in normalized for part in _SENSITIVE_KEY_PARTS):
                raise ValueError(f"Sensitive field is not allowed in {path}.{key}.")
            _reject_sensitive_keys(child, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            _reject_sensitive_keys(child, f"{path}[{index}]")


def settings_from_dict(raw: dict[str, Any] | None) -> CameraSettings:
    """Convert persisted preset settings into the provider's typed settings."""
    values = dict(raw or {})
    _reject_sensitive_keys(values)

    numeric: dict[str, float] = {}
    for key, default in (("pan", 0.0), ("tilt", 0.0), ("zoom", 1.0)):
        value = values.pop(key, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Camera setting '{key}' must be numeric.")
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(f"Camera setting '{key}' must be finite.")
        numeric[key] = number

    # Preserve provider-specific non-core settings, but never credentials.
    return CameraSettings(
        pan=numeric["pan"],
        tilt=numeric["tilt"],
        zoom=numeric["zoom"],
        extras=values or None,
    )


class CameraControlService:
    """Thin application service around the provider contract.

    The caller must perform tenant authorization before invoking these methods.
    Session-bound HTTP endpoints are intentionally deferred until Phase 4.
    """

    def __init__(self, provider: CameraProvider | None = None) -> None:
        self._provider = provider

    def _provider_for(self, camera: Camera) -> CameraProvider:
        return self._provider or get_camera_provider(camera.provider_type)

    async def health(self, camera: Camera) -> CameraHealth:
        return await self._provider_for(camera).health(camera.id)

    async def move(
        self, camera: Camera, settings: dict[str, Any]
    ) -> dict[str, Any]:
        typed = settings_from_dict(settings)
        return await self._provider_for(camera).move(camera.id, typed)

    async def recall_preset(
        self, camera: Camera, preset: CameraPreset
    ) -> dict[str, Any]:
        if preset.camera_id != camera.id:
            # Prevent accidentally applying a preset belonging to another camera.
            raise ValueError("Preset does not belong to the requested camera.")
        typed = settings_from_dict(preset.settings)
        return await self._provider_for(camera).recall_preset(
            camera.id, preset.id, typed
        )


__all__ = ["CameraControlService", "settings_from_dict"]
