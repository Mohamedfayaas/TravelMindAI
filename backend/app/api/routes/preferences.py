"""User preferences routes: get/update travel preferences."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.base import get_db
from app.models.user import User, UserPreferences
from app.schemas.user import (
    UserPreferencesOut,
    UserPreferencesUpdate,
)

router = APIRouter()


async def _get_or_create_prefs(
    db: AsyncSession, user_id: int
) -> UserPreferences:
    """Get existing preferences or create defaults."""
    result = await db.execute(
        select(UserPreferences).where(UserPreferences.user_id == user_id)
    )
    prefs = result.scalar_one_or_none()
    if not prefs:
        prefs = UserPreferences(user_id=user_id)
        db.add(prefs)
        await db.commit()
        await db.refresh(prefs)
    return prefs


@router.get("/preferences", response_model=UserPreferencesOut)
async def get_preferences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the current user's travel preferences."""
    prefs = await _get_or_create_prefs(db, current_user.id)

    # Parse dietary_restrictions from JSON string
    data = {
        "id": prefs.id,
        "user_id": prefs.user_id,
        "dietary_restrictions": json.loads(prefs.dietary_restrictions) if prefs.dietary_restrictions else [],
        "travel_style": prefs.travel_style,
        "preferred_pace": prefs.preferred_pace,
        "updated_at": prefs.updated_at,
    }
    return UserPreferencesOut.model_validate(data)


@router.put("/preferences", response_model=UserPreferencesOut)
async def update_preferences(
    data: UserPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update the current user's travel preferences."""
    prefs = await _get_or_create_prefs(db, current_user.id)

    if data.dietary_restrictions is not None:
        prefs.dietary_restrictions = json.dumps(data.dietary_restrictions)
    if data.travel_style is not None:
        prefs.travel_style = data.travel_style
    if data.preferred_pace is not None:
        prefs.preferred_pace = data.preferred_pace

    await db.commit()
    await db.refresh(prefs)

    # Return updated
    return_data = {
        "id": prefs.id,
        "user_id": prefs.user_id,
        "dietary_restrictions": json.loads(prefs.dietary_restrictions) if prefs.dietary_restrictions else [],
        "travel_style": prefs.travel_style,
        "preferred_pace": prefs.preferred_pace,
        "updated_at": prefs.updated_at,
    }
    return UserPreferencesOut.model_validate(return_data)
