"""Pydantic schemas for packing endpoints."""
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict
from typing import List


class PackingItemIn(BaseModel):
    """Create or update a packing item."""
    item_name: str
    category: str = "other"
    is_checked: bool = False


class PackingItemOut(PackingItemIn):
    """Packing item response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    is_ai_suggested: bool
    created_at: datetime


class PackingListOut(BaseModel):
    """Packing list for a trip."""
    model_config = ConfigDict(from_attributes=True)

    items: List[PackingItemOut]
    total_items: int
    checked_items: int
