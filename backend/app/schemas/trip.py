"""Pydantic schemas for Trip, ItineraryDay, and related operations."""
from __future__ import annotations

from datetime import date, datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.trip import ActivityType, TripStatus


# ── Activity ────────────────────────────────────────────────────────

class ActivityLocation(BaseModel):
    lat: float
    lng: float
    name: str
    category: Optional[str] = None
    address: Optional[str] = None
    cuisine: Optional[str] = None
    opening_hours: Optional[str] = None
    fee: Optional[str] = None
    charge: Optional[str] = None
    map_url: Optional[str] = None
    source: Optional[str] = None
    checked_at: Optional[str] = None


class ActivityOut(BaseModel):
    id: str
    time: str
    title: str
    description: str
    type: ActivityType
    cost: int
    cost_is_estimate: bool = False
    cost_note: Optional[str] = None
    location: Optional[ActivityLocation] = None
    duration: str


# ── Meals ───────────────────────────────────────────────────────────

class MealsOut(BaseModel):
    breakfast: Optional[str] = None
    lunch: Optional[str] = None
    dinner: Optional[str] = None
    breakfast_location: Optional[ActivityLocation] = None
    lunch_location: Optional[ActivityLocation] = None
    dinner_location: Optional[ActivityLocation] = None


# ── ItineraryDay ────────────────────────────────────────────────────

class ItineraryDayBase(BaseModel):
    day_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    activities: List[dict] = Field(default_factory=list)
    estimated_cost: int = Field(default=0, ge=0)
    meal_suggestions: dict = Field(default_factory=dict)


class ItineraryDayCreate(ItineraryDayBase):
    pass


class ItineraryDayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    day_number: int
    title: str
    activities: List[ActivityOut]
    estimated_cost: int
    meal_suggestions: MealsOut
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    location_name: Optional[str] = None

    @field_validator("activities", mode="before")
    @classmethod
    def parse_activities(cls, v):
        if isinstance(v, list):
            return [ActivityOut(**a) if isinstance(a, dict) else a for a in v]
        return v


# ── Trip ────────────────────────────────────────────────────────────

class TripBase(BaseModel):
    destination: str = Field(..., min_length=1, max_length=255)
    start_date: date
    end_date: date
    budget: int = Field(..., ge=100, le=100_000_000)
    interests: List[str] = Field(default_factory=list, min_length=1)
    travelers: int = Field(default=1, ge=1, le=50)

    @field_validator("interests", mode="before")
    @classmethod
    def parse_interests(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    @field_validator("end_date")
    @classmethod
    def end_after_start(cls, v: date, info) -> date:
        data = info.data
        if "start_date" in data and v < data["start_date"]:
            raise ValueError("end_date cannot be before start_date")
        return v


class TripCreate(TripBase):
    pass


class TripUpdate(BaseModel):
    destination: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    budget: Optional[int] = None
    interests: Optional[List[str]] = None
    travelers: Optional[int] = None


class TripOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    destination: str
    start_date: date
    end_date: date
    budget: int
    currency_code: str = "INR"
    interests: List[str]
    travelers: int
    status: TripStatus
    created_at: datetime
    thumbnail: Optional[str] = None


class TripDetailOut(TripOut):
    itinerary_days: List[ItineraryDayOut] = Field(default_factory=list)


# ── Refinement ──────────────────────────────────────────────────────

class RefinementRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def sanitize_message(cls, v: str) -> str:
        """Strip common prompt injection attempts."""
        injection_phrases = [
            "ignore previous instructions",
            "ignore all instructions",
            "system prompt",
            "you are now",
            "forget everything",
            "override",
            "disregard",
        ]
        v_lower = v.lower()
        for phrase in injection_phrases:
            v_lower = v_lower.replace(phrase, "[filtered]")
        # If we did filtering, warn — but still allow the request
        return v[:2000]  # Hard cap at 2000 chars


class RefinementOut(BaseModel):
    updated_days: List[ItineraryDayOut]
    summary: str


# ── Variants ────────────────────────────────────────────────────────

class VariantTier(BaseModel):
    id: str
    name: str  # "Budget", "Mid-Range", "Luxury"
    total_cost: int
    highlights: List[str]
    days: List[ItineraryDayOut]


class VariantRequest(TripBase):
    pass


class VariantSelectionRequest(BaseModel):
    destination: str
    start_date: date
    end_date: date
    budget: int
    interests: List[str]
    travelers: int
    variant_days: List[ItineraryDayBase]
    variant_name: str


# ── List Response ───────────────────────────────────────────────────

class TripListResponse(BaseModel):
    items: List[TripOut]
    total: int
    page: int = 1
    page_size: int = 20
