from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Measurements(BaseModel):
    model_config = ConfigDict(extra="forbid")

    temperatureC: float = Field(ge=-40, le=250)
    currentA: float = Field(ge=0, le=500)
    state: Literal["running", "stopped", "idle", "fault"]


class TelemetryMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schemaVersion: Literal[1]
    deviceId: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    observedAt: datetime
    sequence: int = Field(ge=0)
    measurements: Measurements

    @field_validator("observedAt")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("observedAt must include a timezone")
        return value
