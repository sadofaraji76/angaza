"""Deterministic adaptive media resilience engine.

This module is independent of database, session persistence,
Redis, WebSockets and physical streaming infrastructure.

A future transport adapter must authenticate and authorize
session recipients before delivering events.
"""
from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol
from uuid import UUID


class BandwidthProfile(StrEnum):
    NORMAL = "normal"
    CONSTRAINED = "constrained"
    POOR = "poor"
    CONGESTED = "congested"
    OUTAGE = "outage"


class MediaStatus(StrEnum):
    OK = "ok"
    DEGRADED = "degraded"
    DOWN = "down"


class MediaLayer(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    AUDIO_ONLY = "audio_only"
    NONE = "none"


@dataclass(frozen=True, slots=True)
class MediaState:
    status: MediaStatus
    active_layer: MediaLayer
    reconnect_hint: bool = False


@dataclass(frozen=True, slots=True)
class MediaStatusEvent:
    type: str
    session_id: UUID
    status: MediaStatus
    active_layer: MediaLayer
    reconnect_hint: bool
    audience: str = "session_parties"


class MediaEventSink(Protocol):
    def __call__(
        self, event: MediaStatusEvent
    ) -> Awaitable[None] | None:
        ...


EventSink = Callable[[MediaStatusEvent], Awaitable[None] | None]


PROFILE_STATES: dict[BandwidthProfile, MediaState] = {
    BandwidthProfile.NORMAL: MediaState(
        MediaStatus.OK, MediaLayer.HIGH
    ),
    BandwidthProfile.CONSTRAINED: MediaState(
        MediaStatus.DEGRADED, MediaLayer.MEDIUM
    ),
    BandwidthProfile.POOR: MediaState(
        MediaStatus.DEGRADED, MediaLayer.LOW
    ),
    BandwidthProfile.CONGESTED: MediaState(
        MediaStatus.DEGRADED, MediaLayer.AUDIO_ONLY
    ),
    BandwidthProfile.OUTAGE: MediaState(
        MediaStatus.DOWN, MediaLayer.NONE, True
    ),
}


class MediaResilienceEngine:
    """Maps network profiles to per-session adaptive media states."""

    def __init__(self, event_sink: EventSink | None = None) -> None:
        self._states: dict[UUID, MediaState] = {}
        self._event_sink = event_sink

    def get_state(self, session_id: UUID) -> MediaState:
        return self._states.get(
            session_id,
            PROFILE_STATES[BandwidthProfile.NORMAL],
        )

    async def apply_profile(
        self,
        session_id: UUID,
        profile: BandwidthProfile | str,
    ) -> MediaState:
        try:
            normalized = BandwidthProfile(profile)
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Unsupported bandwidth profile: {profile}"
            ) from exc

        next_state = PROFILE_STATES[normalized]
        previous_state = self.get_state(session_id)

        self._states[session_id] = next_state

        if (
            previous_state != next_state
            and self._event_sink is not None
        ):
            event = MediaStatusEvent(
                type="media.status",
                session_id=session_id,
                status=next_state.status,
                active_layer=next_state.active_layer,
                reconnect_hint=next_state.reconnect_hint,
            )
            result = self._event_sink(event)
            if inspect.isawaitable(result):
                await result

        return next_state

    def remove_session(self, session_id: UUID) -> None:
        """Release state when the owning session ends."""
        self._states.pop(session_id, None)

    @property
    def tracked_session_count(self) -> int:
        return len(self._states)
