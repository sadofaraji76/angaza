from __future__ import annotations

import unittest
from uuid import uuid4

from angaza.modules.media.resilience import (
    BandwidthProfile,
    MediaLayer,
    MediaResilienceEngine,
    MediaStatus,
)


class MediaResilienceTests(unittest.IsolatedAsyncioTestCase):

    async def test_normal_uses_high_layer(self):
        engine = MediaResilienceEngine()
        state = await engine.apply_profile(uuid4(), "normal")
        self.assertEqual(state.status, MediaStatus.OK)
        self.assertEqual(state.active_layer, MediaLayer.HIGH)

    async def test_constrained_uses_medium_layer(self):
        engine = MediaResilienceEngine()
        state = await engine.apply_profile(uuid4(), "constrained")
        self.assertEqual(state.status, MediaStatus.DEGRADED)
        self.assertEqual(state.active_layer, MediaLayer.MEDIUM)

    async def test_poor_uses_low_layer(self):
        engine = MediaResilienceEngine()
        state = await engine.apply_profile(uuid4(), "poor")
        self.assertEqual(state.status, MediaStatus.DEGRADED)
        self.assertEqual(state.active_layer, MediaLayer.LOW)

    async def test_congested_falls_back_to_audio_only(self):
        engine = MediaResilienceEngine()
        state = await engine.apply_profile(uuid4(), "congested")
        self.assertEqual(state.status, MediaStatus.DEGRADED)
        self.assertEqual(state.active_layer, MediaLayer.AUDIO_ONLY)

    async def test_outage_disables_media(self):
        engine = MediaResilienceEngine()
        state = await engine.apply_profile(uuid4(), "outage")
        self.assertEqual(state.status, MediaStatus.DOWN)
        self.assertEqual(state.active_layer, MediaLayer.NONE)
        self.assertTrue(state.reconnect_hint)

    async def test_all_adaptive_layers_can_be_reached(self):
        engine = MediaResilienceEngine()
        session_id = uuid4()

        expected = [
            ("normal", MediaLayer.HIGH),
            ("constrained", MediaLayer.MEDIUM),
            ("poor", MediaLayer.LOW),
            ("congested", MediaLayer.AUDIO_ONLY),
            ("outage", MediaLayer.NONE),
        ]

        for profile, layer in expected:
            state = await engine.apply_profile(session_id, profile)
            self.assertEqual(state.active_layer, layer)

    async def test_recovery_restores_high_layer(self):
        engine = MediaResilienceEngine()
        session_id = uuid4()

        await engine.apply_profile(session_id, "outage")
        state = await engine.apply_profile(session_id, "normal")

        self.assertEqual(state.status, MediaStatus.OK)
        self.assertEqual(state.active_layer, MediaLayer.HIGH)
        self.assertFalse(state.reconnect_hint)

    async def test_transition_emits_media_status_event(self):
        events = []
        engine = MediaResilienceEngine(event_sink=events.append)
        session_id = uuid4()

        await engine.apply_profile(session_id, "normal")
        await engine.apply_profile(session_id, "constrained")

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].type, "media.status")
        self.assertEqual(events[0].session_id, session_id)
        self.assertEqual(events[0].status, MediaStatus.DEGRADED)
        self.assertEqual(events[0].active_layer, MediaLayer.MEDIUM)
        self.assertEqual(events[0].audience, "session_parties")

    async def test_unchanged_state_does_not_emit_duplicate(self):
        events = []
        engine = MediaResilienceEngine(event_sink=events.append)
        session_id = uuid4()

        await engine.apply_profile(session_id, "poor")
        await engine.apply_profile(session_id, "poor")

        self.assertEqual(len(events), 1)

    async def test_each_layer_transition_emits_event(self):
        events = []
        engine = MediaResilienceEngine(event_sink=events.append)
        session_id = uuid4()

        for profile in (
            "normal", "constrained", "poor",
            "congested", "outage",
        ):
            await engine.apply_profile(session_id, profile)

        self.assertEqual(len(events), 4)
        self.assertEqual(
            [event.active_layer for event in events],
            [
                MediaLayer.MEDIUM,
                MediaLayer.LOW,
                MediaLayer.AUDIO_ONLY,
                MediaLayer.NONE,
            ],
        )

    async def test_recovery_emits_transition_event(self):
        events = []
        engine = MediaResilienceEngine(event_sink=events.append)
        session_id = uuid4()

        await engine.apply_profile(session_id, "outage")
        await engine.apply_profile(session_id, "normal")

        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].status, MediaStatus.DOWN)
        self.assertEqual(events[1].status, MediaStatus.OK)

    async def test_sessions_are_isolated(self):
        engine = MediaResilienceEngine()
        session_a = uuid4()
        session_b = uuid4()

        await engine.apply_profile(session_a, "outage")
        await engine.apply_profile(session_b, "normal")

        self.assertEqual(
            engine.get_state(session_a).status, MediaStatus.DOWN
        )
        self.assertEqual(
            engine.get_state(session_b).status, MediaStatus.OK
        )

    async def test_remove_session_releases_state(self):
        engine = MediaResilienceEngine()
        session_id = uuid4()

        await engine.apply_profile(session_id, "outage")
        self.assertEqual(engine.tracked_session_count, 1)

        engine.remove_session(session_id)

        self.assertEqual(engine.tracked_session_count, 0)
        self.assertEqual(
            engine.get_state(session_id).status, MediaStatus.OK
        )

    async def test_invalid_profile_is_rejected(self):
        engine = MediaResilienceEngine()

        with self.assertRaises(ValueError):
            await engine.apply_profile(uuid4(), "unknown")

    async def test_async_event_sink(self):
        events = []

        async def sink(event):
            events.append(event)

        engine = MediaResilienceEngine(event_sink=sink)
        await engine.apply_profile(uuid4(), "outage")

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].status, MediaStatus.DOWN)

    async def test_default_state_is_normal(self):
        engine = MediaResilienceEngine()
        state = engine.get_state(uuid4())

        self.assertEqual(state.status, MediaStatus.OK)
        self.assertEqual(state.active_layer, MediaLayer.HIGH)


if __name__ == "__main__":
    unittest.main()
