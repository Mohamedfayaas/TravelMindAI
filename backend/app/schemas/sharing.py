"""Pydantic schemas for sharing/public trip endpoints."""
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict
from typing import Optional, List

from app.schemas.trip import TripDetailOut


class SharedTripOut(BaseModel):
    """Shared trip response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    share_token: str
    is_public: bool
    view_count: int
    created_at: datetime


class PublicTripView(BaseModel):
    """Public read-only trip view (no owner email or sensitive data)."""
    id: int
    destination: str
    start_date: str
    end_date: str
    budget: int
    currency_code: str = "INR"
    interests: List[str]
    travelers: int
    itinerary_days: List[dict]  # Contains ItineraryDayOut dicts
    shared_at: datetime


class CopyTripRequest(BaseModel):
    """Request to copy a shared trip into user's account."""
    pass


class CopyTripResponse(BaseModel):
    """Response after copying a trip."""
    new_trip_id: int
    message: str
