from __future__ import annotations

import asyncio
import time
import unittest
import uuid
from types import SimpleNamespace

from angaza.modules.cameras.control import (
    CameraControlService,
    settings_from_dict,
)
from angaza.modules.cameras.providers import (
    CameraSettings,
    HardwareCameraProvider,
    SimulatedCameraProvider,
)
from angaza.modules.cameras.providers.hardware import ProviderNotConfiguredError
from angaza.modules.cameras.schemas import CameraResponse


class CameraProviderContractTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.provider = SimulatedCameraProvider()
        self.camera_id = uuid.uuid4()
        self.preset_id = uuid.uuid4()

    async def test_health_online_degraded_and_down(self) -> None:
        health = await self.provider.health(self.camera_id)
        self.assertEqual(health.status, "online")

        self.provider.set_degraded(self.camera_id)
        health = await self.provider.health(self.camera_id)
        self.assertEqual(health.status, "degraded")

        self.provider.set_down(self.camera_id)
        health = await self.provider.health(self.camera_id)
        self.assertEqual(health.status, "error")
        self.assertFalse(health.details["available"])

    async def test_move_updates_deterministic_position(self) -> None:
        settings = CameraSettings(pan=12.5, tilt=-4.0, zoom=2.0)
        result = await self.provider.move(self.camera_id, settings)
        self.assertEqual(result["camera_id"], str(self.camera_id))
        self.assertEqual(self.provider.current_position(self.camera_id), settings)

    async def test_preset_recall_is_fast_and_restores_position(self) -> None:
        settings = CameraSettings(pan=30.0, tilt=5.0, zoom=3.0)
        started = time.perf_counter()
        result = await self.provider.recall_preset(
            self.camera_id, self.preset_id, settings
        )
        elapsed_ms = (time.perf_counter() - started) * 1000
        self.assertTrue(result["recalled"])
        self.assertEqual(result["preset_id"], str(self.preset_id))
        self.assertEqual(self.provider.current_position(self.camera_id), settings)
        self.assertLess(elapsed_ms, 200.0, f"Recall took {elapsed_ms:.2f}ms")

    async def test_down_camera_rejects_move_and_recall(self) -> None:
        self.provider.set_down(self.camera_id)
        with self.assertRaises(RuntimeError):
            await self.provider.move(
                self.camera_id, CameraSettings()
            )
        with self.assertRaises(RuntimeError):
            await self.provider.recall_preset(
                self.camera_id, self.preset_id, CameraSettings()
            )

    async def test_hardware_stub_fails_closed(self) -> None:
        hardware = HardwareCameraProvider(configured=False)
        with self.assertRaises(ProviderNotConfiguredError):
            await hardware.health(self.camera_id)
        with self.assertRaises(ProviderNotConfiguredError):
            await hardware.move(self.camera_id, CameraSettings())
        with self.assertRaises(ProviderNotConfiguredError):
            await hardware.recall_preset(
                self.camera_id, self.preset_id, CameraSettings()
            )


class CameraControlServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_service_moves_and_recalls_preset(self) -> None:
        provider = SimulatedCameraProvider()
        service = CameraControlService(provider)
        camera_id = uuid.uuid4()
        camera = SimpleNamespace(id=camera_id, provider_type="simulated")
        preset = SimpleNamespace(
            id=uuid.uuid4(),
            camera_id=camera_id,
            settings={"pan": 15, "tilt": 2, "zoom": 1.5, "focus_mode": "auto"},
        )

        moved = await service.move(camera, {"pan": 3, "tilt": 4, "zoom": 2})
        self.assertEqual(moved["position"]["pan"], 3.0)

        recalled = await service.recall_preset(camera, preset)
        self.assertTrue(recalled["recalled"])
        self.assertEqual(provider.current_position(camera_id).pan, 15.0)
        self.assertEqual(
            provider.current_position(camera_id).extras, {"focus_mode": "auto"}
        )

    async def test_service_rejects_preset_from_another_camera(self) -> None:
        service = CameraControlService(SimulatedCameraProvider())
        camera = SimpleNamespace(id=uuid.uuid4(), provider_type="simulated")
        preset = SimpleNamespace(
            id=uuid.uuid4(), camera_id=uuid.uuid4(), settings={}
        )
        with self.assertRaises(ValueError):
            await service.recall_preset(camera, preset)


class SettingsAndResponseSafetyTests(unittest.TestCase):
    def test_settings_conversion_and_defaults(self) -> None:
        settings = settings_from_dict({"pan": 10, "tilt": -2, "zoom": 2, "focus": "auto"})
        self.assertEqual((settings.pan, settings.tilt, settings.zoom), (10.0, -2.0, 2.0))
        self.assertEqual(settings.extras, {"focus": "auto"})

        defaults = settings_from_dict({})
        self.assertEqual((defaults.pan, defaults.tilt, defaults.zoom), (0.0, 0.0, 1.0))

    def test_settings_reject_non_numeric_or_non_finite_values(self) -> None:
        for raw in ({"pan": "left"}, {"zoom": True}, {"tilt": float("nan")}):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                settings_from_dict(raw)

    def test_settings_reject_sensitive_keys_recursively(self) -> None:
        for raw in (
            {"password": "x"},
            {"provider": {"api_key": "x"}},
            {"stream_url": "rtsp://example"},
            {"nested": [{"access_token": "x"}]},
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                settings_from_dict(raw)

    def test_camera_response_has_no_connection_or_credential_fields(self) -> None:
        fields = set(CameraResponse.model_fields)
        forbidden = {
            "stream_url", "provider_camera_id", "password", "secret",
            "token", "credential", "api_key", "username",
        }
        self.assertTrue(fields.isdisjoint(forbidden), fields & forbidden)


if __name__ == "__main__":
    unittest.main(verbosity=2)
