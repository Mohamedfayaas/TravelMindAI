"""Routes for sharing and public trip access."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models.trip import Trip, ItineraryDay
from app.models.user import User
from app.models.sharing import SharedTrip
from app.schemas.trip import ItineraryDayOut, TripDetailOut
from app.schemas.sharing import SharedTripOut, PublicTripView, CopyTripResponse

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Helpers ─────────────────────────────────────────────────────────

def _serialize_itinerary_days(days: list[ItineraryDay]) -> list[dict]:
    """Convert ORM ItineraryDay objects to dicts."""
    result = []
    for day in days:
        activities = day.activities if isinstance(day.activities, list) else json.loads(day.activities or "[]")
        meals = day.meal_suggestions if isinstance(day.meal_suggestions, dict) else json.loads(day.meal_suggestions or "{}")
        result.append({
            "id": day.id,
            "trip_id": day.trip_id,
            "day_number": day.day_number,
            "title": day.title,
            "activities": activities,
            "estimated_cost": day.estimated_cost,
            "meal_suggestions": meals,
            "location_lat": day.location_lat,
            "location_lng": day.location_lng,
            "location_name": day.location_name,
        })
    return result


# ── Create Share Link ───────────────────────────────────────────────

@router.post("/trips/{trip_id}/share", response_model=SharedTripOut)
async def create_share_link(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a public share link for a trip.
    
    Only the trip owner can create a share link.
    Returns the share token which can be used to access the trip publicly.
    """
    # Get trip
    q = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = q.scalar_one_or_none()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )
    
    # Check ownership
    if trip.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this trip",
        )
    
    # Check if already shared
    q_existing = await db.execute(
        select(SharedTrip).where(SharedTrip.trip_id == trip_id)
    )
    existing = q_existing.scalar_one_or_none()
    if existing:
        return existing
    
    # Create share link
    shared_trip = SharedTrip(
        trip_id=trip_id,
        share_token=SharedTrip.generate_share_token(),
        is_public=True,
    )
    db.add(shared_trip)
    await db.commit()
    await db.refresh(shared_trip)
    
    logger.info(f"Created share link for trip {trip_id}: token={shared_trip.share_token}")
    return shared_trip


# ── View Public Trip ────────────────────────────────────────────────

@router.get("/public/trips/{token}", response_model=PublicTripView)
async def view_public_trip(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    """View a publicly shared trip without authentication.
    
    The trip can only be viewed if:
    1. A SharedTrip record with this token exists
    2. is_public is True
    
    Does NOT include owner email or personal information.
    """
    # Get share link
    q = await db.execute(
        select(SharedTrip).where(SharedTrip.share_token == token)
    )
    shared = q.scalar_one_or_none()
    if not shared:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shared trip not found",
        )
    
    if not shared.is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This trip is no longer shared",
        )
    
    # Get trip
    q_trip = await db.execute(select(Trip).where(Trip.id == shared.trip_id))
    trip = q_trip.scalar_one_or_none()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )
    
    # Increment view count
    shared.view_count += 1
    db.add(shared)
    await db.commit()
    
    # Get itinerary days
    await db.refresh(trip, attribute_names=["itinerary_days"])
    days_dict = _serialize_itinerary_days(trip.itinerary_days)
    
    interests = trip.interests if isinstance(trip.interests, list) else json.loads(trip.interests or "[]")
    
    return PublicTripView(
        id=trip.id,
        destination=trip.destination,
        start_date=trip.start_date.isoformat(),
        end_date=trip.end_date.isoformat(),
        budget=trip.budget,
        currency_code=trip.currency_code,
        interests=interests,
        travelers=trip.travelers,
        itinerary_days=days_dict,
        shared_at=shared.created_at,
    )


# ── Copy Shared Trip ────────────────────────────────────────────────

@router.post("/public/trips/{token}/copy", response_model=CopyTripResponse)
async def copy_shared_trip(
    token: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Copy a publicly shared trip into the user's account.
    
    Creates a new trip with the same itinerary, but:
    - Owned by the current user
    - Does NOT include DayFeedback from the original
    - Does NOT include sharing metadata
    - Has its own new trip ID
    """
    # Get share link
    q_shared = await db.execute(
        select(SharedTrip).where(SharedTrip.share_token == token)
    )
    shared = q_shared.scalar_one_or_none()
    if not shared:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shared trip not found",
        )
    
    if not shared.is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This trip is no longer shared",
        )
    
    # Get original trip
    q_trip = await db.execute(select(Trip).where(Trip.id == shared.trip_id))
    original_trip = q_trip.scalar_one_or_none()
    if not original_trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )
    
    # Create new trip (copy)
    new_trip = Trip(
        user_id=current_user.id,
        destination=original_trip.destination,
        start_date=original_trip.start_date,
        end_date=original_trip.end_date,
        budget=original_trip.budget,
        interests=original_trip.interests,
        travelers=original_trip.travelers,
        status=original_trip.status,
    )
    db.add(new_trip)
    await db.flush()
    
    # Copy itinerary days (but NOT feedback)
    await db.refresh(original_trip, attribute_names=["itinerary_days"])
    for day in original_trip.itinerary_days:
        new_day = ItineraryDay(
            trip_id=new_trip.id,
            day_number=day.day_number,
            title=day.title,
            activities=day.activities,  # Already in correct format
            estimated_cost=day.estimated_cost,
            meal_suggestions=day.meal_suggestions,
            location_lat=day.location_lat,
            location_lng=day.location_lng,
            location_name=day.location_name,
        )
        db.add(new_day)
    
    await db.commit()
    logger.info(f"User {current_user.id} copied trip {original_trip.id} as {new_trip.id}")
    
    return CopyTripResponse(
        new_trip_id=new_trip.id,
        message=f"Trip copied successfully as Trip #{new_trip.id}",
    )
