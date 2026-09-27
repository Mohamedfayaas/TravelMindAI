"""Routes for packing checklist management."""
from __future__ import annotations

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models.trip import Trip
from app.models.user import User
from app.models.packing import PackingItem
from app.schemas.packing import PackingItemIn, PackingItemOut, PackingListOut

logger = logging.getLogger(__name__)
router = APIRouter()


def _check_trip_ownership(trip: Trip, user: User) -> None:
    """Ensure user owns the trip."""
    if trip.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this trip",
        )


# ── List Packing Items ───────────────────────────────────────────────

@router.get("/trips/{trip_id}/packing-items", response_model=PackingListOut)
async def list_packing_items(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get packing checklist for a trip."""
    # Get trip
    q = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = q.scalar_one_or_none()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )

    _check_trip_ownership(trip, current_user)

    # Get items
    q_items = await db.execute(
        select(PackingItem).where(PackingItem.trip_id == trip_id).order_by(PackingItem.created_at)
    )
    items = q_items.scalars().all()

    checked_count = sum(1 for item in items if item.is_checked)

    return PackingListOut(
        items=items,
        total_items=len(items),
        checked_items=checked_count,
    )


# ── Add Packing Item ────────────────────────────────────────────────

@router.post("/trips/{trip_id}/packing-items", response_model=PackingItemOut, status_code=status.HTTP_201_CREATED)
async def add_packing_item(
    trip_id: int,
    data: PackingItemIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add an item to the packing checklist."""
    # Get trip
    q = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = q.scalar_one_or_none()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )

    _check_trip_ownership(trip, current_user)

    # Create item
    item = PackingItem(
        trip_id=trip_id,
        item_name=data.item_name,
        category=data.category,
        is_checked=data.is_checked,
        is_ai_suggested=False,
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)

    logger.info(f"Added packing item: {item.item_name} for trip {trip_id}")
    return item


# ── Update Packing Item ─────────────────────────────────────────────

@router.patch("/trips/{trip_id}/packing-items/{item_id}", response_model=PackingItemOut)
async def update_packing_item(
    trip_id: int,
    item_id: int,
    data: PackingItemIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a packing item (e.g., toggle checked status)."""
    # Get trip
    q = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = q.scalar_one_or_none()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )

    _check_trip_ownership(trip, current_user)

    # Get item
    q_item = await db.execute(
        select(PackingItem).where(
            (PackingItem.id == item_id) & (PackingItem.trip_id == trip_id)
        )
    )
    item = q_item.scalar_one_or_none()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Packing item not found",
        )

    # Update
    item.item_name = data.item_name
    item.category = data.category
    item.is_checked = data.is_checked

    db.add(item)
    await db.commit()
    await db.refresh(item)

    logger.info(f"Updated packing item {item_id}: checked={item.is_checked}")
    return item


# ── Delete Packing Item ─────────────────────────────────────────────

@router.delete("/trips/{trip_id}/packing-items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_packing_item(
    trip_id: int,
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a packing item."""
    # Get trip
    q = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = q.scalar_one_or_none()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )

    _check_trip_ownership(trip, current_user)

    # Get item
    q_item = await db.execute(
        select(PackingItem).where(
            (PackingItem.id == item_id) & (PackingItem.trip_id == trip_id)
        )
    )
    item = q_item.scalar_one_or_none()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Packing item not found",
        )

    # Delete
    await db.delete(item)
    await db.commit()

    logger.info(f"Deleted packing item {item_id}")
