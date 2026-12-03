"""Strict schemas that the AI must return — used for validation + prompting."""
from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class AIActivityLocation(BaseModel):
    """Geographic location for an activity."""
    lat: float = Field(..., description="Latitude of the location")
    lng: float = Field(..., description="Longitude of the location")
    name: str = Field(..., description="Human-readable location name")
    category: Optional[str] = None
    address: Optional[str] = None
    cuisine: Optional[str] = None
    opening_hours: Optional[str] = None
    fee: Optional[str] = None
    charge: Optional[str] = None
    map_url: Optional[str] = None
    source: Optional[str] = None
    checked_at: Optional[str] = None


class AIActivity(BaseModel):
    """A single activity within a day."""
    id: str = Field(..., description="Unique activity identifier (activity-{day}-{index})")
    time: str = Field(..., description="Start time in HH:MM 24-hour format, e.g. '09:00'")
    title: str = Field(..., description="Short activity name, e.g. 'Tokyo Tower Visit'")
    description: str = Field(..., description="1-2 sentence engaging description of the activity")
    type: str = Field(..., description="One of: sightseeing, food, adventure, relaxation, culture, shopping, nightlife, transit")
    cost: int = Field(..., ge=0, description="Approximate destination-local activity fee for the whole traveler group")
    cost_is_estimate: bool = False
    cost_note: Optional[str] = None
    location: Optional[AIActivityLocation] = Field(None, description="Geographic coordinates if known")
    duration: str = Field(..., description="Duration as human-readable string, e.g. '2 hours'")

    @field_validator("id", "duration", mode="before")
    @classmethod
    def stringify_id_and_duration(cls, value):
        if value is None:
            return value
        return str(value)


class AIMeals(BaseModel):
    """Meal suggestions for a day."""
    breakfast: Optional[str] = Field(None, description="Breakfast suggestion with restaurant name or type")
    lunch: Optional[str] = Field(None, description="Lunch suggestion")
    dinner: Optional[str] = Field(None, description="Dinner suggestion")
    breakfast_location: Optional[AIActivityLocation] = None
    lunch_location: Optional[AIActivityLocation] = None
    dinner_location: Optional[AIActivityLocation] = None


class AIItineraryDay(BaseModel):
    """One day of the itinerary."""
    day: int = Field(..., ge=1, description="Day number starting from 1")
    title: str = Field(..., description="Themed day title, e.g. 'Day 1: Arrival & City Exploration'")
    activities: List[AIActivity] = Field(..., min_length=2, description="List of activities for this day")
    estimated_cost: int = Field(..., ge=0, description="Sum of activity fees in destination-local currency; excludes accommodation, meals, and local transport")
    meals: AIMeals = Field(default_factory=AIMeals, description="Meal suggestions for the day")
    location: Optional[AIActivityLocation] = Field(None, description="Primary location for this day")


class AIItineraryResponse(BaseModel):
    """Top-level response the AI must produce."""
    days: List[AIItineraryDay] = Field(..., min_length=1, description="Complete day-by-day itinerary")


# ── Refinement ──────────────────────────────────────────────────────

class AIRefinementResponse(BaseModel):
    """Response for a refinement request — only modified days are returned."""
    modified_days: List[AIItineraryDay] = Field(..., description="Only the days that were modified")
    summary: str = Field(..., description="Brief summary of changes made")


# ── Variant ────────────────────────────────────────────────────────

class AIVariantResponse(BaseModel):
    """Response for a variant generation request."""
    tier_name: str = Field(..., description="One of: Budget, Mid-Range, Luxury")
    total_cost_estimate: int = Field(..., description="Estimated total trip cost in destination-local currency")
    highlights: List[str] = Field(..., description="Key features of this tier")
    days: List[AIItineraryDay] = Field(..., description="Day-by-day itinerary for this tier")


class AIVariantsResponse(BaseModel):
    """Container for all three variant responses."""
    variants: List[AIVariantResponse] = Field(..., min_length=1, max_length=3)
