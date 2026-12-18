from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CameraCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    provider_type: Literal["simulated", "hardware"] = "simulated"
    camera_metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("name")
    @classmethod
    def strip_camera_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Camera name cannot be blank.")
        return value


class CameraUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    camera_metadata: dict[str, Any] | None = None

    @field_validator("name")
    @classmethod
    def strip_camera_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Camera name cannot be blank.")
        return value


class CameraResponse(BaseModel):
    # Deliberately excludes stream_url/provider_camera_id and all credentials.
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    store_id: UUID
    name: str
    provider_type: str
    status: str
    camera_metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class CameraListResponse(BaseModel):
    store_id: UUID
    cameras: list[CameraResponse]


class CameraPresetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    settings: dict[str, Any] = Field(default_factory=dict)

    @field_validator("name")
    @classmethod
    def strip_preset_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Preset name cannot be blank.")
        return value


class CameraPresetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    settings: dict[str, Any] | None = None

    @field_validator("name")
    @classmethod
    def strip_preset_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Preset name cannot be blank.")
        return value


class CameraPresetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    camera_id: UUID
    name: str
    description: str | None
    settings: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class CameraPresetListResponse(BaseModel):
    camera_id: UUID
    presets: list[CameraPresetResponse]


class CameraTestResponse(BaseModel):
    camera_id: UUID
    provider: str
    status: str
    details: dict[str, Any]
