"""Routes for smart AI packing assistance."""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models.packing import PackingItem
from app.models.trip import Trip
from app.models.user import User
from app.schemas.packing_assistant import (
    PackingAssistantApplyRequest,
    PackingAssistantOut,
)
from app.schemas.packing import PackingItemOut
from app.services.packing_assistant_service import PackingAssistantService

router = APIRouter()


@router.get("/trips/{trip_id}/packing-assistant", response_model=PackingAssistantOut)
async def get_smart_packing_list(
    trip_id: int,
    weather: Optional[str] = Query(None, description="Optional weather summary to improve recommendations"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a smart packing list for a trip using AI and travel context."""
    q = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = q.scalar_one_or_none()
    if not trip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    if trip.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this trip")

    preferences = None
    if current_user.preferences:
        preferences = {
            "travel_style": current_user.preferences.travel_style.value if current_user.preferences.travel_style else None,
            "preferred_pace": current_user.preferences.preferred_pace.value if current_user.preferences.preferred_pace else None,
            "dietary_restrictions": [],
        }
        if current_user.preferences.dietary_restrictions:
            try:
                import json

                preferences["dietary_restrictions"] = json.loads(current_user.preferences.dietary_restrictions)
            except Exception:
                preferences["dietary_restrictions"] = []

    service = PackingAssistantService()
    result = await service.generate_packing_list(
        destination=trip.destination,
        start_date=trip.start_date,
        end_date=trip.end_date,
        weather_conditions=weather,
        preferences=preferences,
        travelers=trip.travelers,
    )
    return PackingAssistantOut(**result)


@router.post(
    "/trips/{trip_id}/packing-assistant/apply",
    response_model=list[PackingItemOut],
    status_code=status.HTTP_201_CREATED,
)
async def apply_packing_suggestions(
    trip_id: int,
    payload: PackingAssistantApplyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Persist AI-generated packing suggestions into the trip's checklist."""
    q = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = q.scalar_one_or_none()
    if not trip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    if trip.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this trip")

    items = []
    for item_data in payload.items:
        item = PackingItem(
            trip_id=trip_id,
            item_name=item_data.item_name,
            category=item_data.category,
            is_checked=False,
            is_ai_suggested=True,
        )
        db.add(item)
        items.append(item)

    await db.commit()
    for item in items:
        await db.refresh(item)

    return items
