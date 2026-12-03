"""Request and response models for live transport status tracking."""
from datetime import date, datetime
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


class TransportTrackerCreate(BaseModel):
    mode: Literal["flight", "train"]
    identifier: str = Field(min_length=2, max_length=20)
    travel_date: date
    alert_enabled: bool = True

    @field_validator("identifier")
    @classmethod
    def normalize_identifier(cls, value: str, info: ValidationInfo) -> str:
        normalized = "".join(value.upper().split())
        mode = info.data.get("mode")
        if mode == "flight":
            if not re.fullmatch(r"[A-Z0-9]{2,3}\d{1,4}[A-Z]?", normalized):
                raise ValueError("Enter a flight code such as AI123.")
        elif mode == "train":
            if not normalized.isdigit() or len(normalized) != 5:
                raise ValueError("Enter the five-digit train number.")
        return normalized


class TransportTrackerOut(BaseModel):
    id: int
    trip_id: int
    mode: Literal["flight", "train"]
    identifier: str
    travel_date: date
    alert_enabled: bool
    status: str | None = None
    delay_minutes: int | None = None
    current_location: str | None = None
    origin: str | None = None
    destination: str | None = None
    scheduled_departure: str | None = None
    estimated_departure: str | None = None
    scheduled_arrival: str | None = None
    estimated_arrival: str | None = None
    provider_name: str | None = None
    provider_configured: bool
    last_checked_at: datetime | None = None
    alert_triggered: bool = False

    model_config = ConfigDict(from_attributes=True)
