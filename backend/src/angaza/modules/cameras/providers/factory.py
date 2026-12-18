from __future__ import annotations

from .base import CameraProvider
from .hardware import HardwareCameraProvider
from .simulated import SimulatedCameraProvider

_SIMULATOR = SimulatedCameraProvider()


def get_camera_provider(provider_type: str) -> CameraProvider:
    if provider_type == "simulated":
        return _SIMULATOR
    if provider_type == "hardware":
        return HardwareCameraProvider(configured=False)
    raise ValueError(f"Unsupported camera provider type: {provider_type}")
