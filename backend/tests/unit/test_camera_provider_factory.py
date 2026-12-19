import pytest

from angaza.modules.cameras.providers.factory import get_camera_provider
from angaza.modules.cameras.providers.hardware import HardwareCameraProvider
from angaza.modules.cameras.providers.simulated import SimulatedCameraProvider


def test_factory_returns_simulated_provider():
    provider = get_camera_provider("simulated")
    assert isinstance(provider, SimulatedCameraProvider)


def test_factory_reuses_simulated_provider_instance():
    first = get_camera_provider("simulated")
    second = get_camera_provider("simulated")
    assert first is second


def test_factory_returns_unconfigured_hardware_provider():
    provider = get_camera_provider("hardware")
    assert isinstance(provider, HardwareCameraProvider)
    assert provider.configured is False


def test_factory_rejects_unknown_provider():
    with pytest.raises(ValueError, match="Unsupported camera provider"):
        get_camera_provider("unknown")
