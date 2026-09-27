"""Schemas for AI assisted packing list generation."""
from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class PackingCategory(str, Enum):
    clothing = "clothing"
    toiletries = "toiletries"
    documents = "documents"
    electronics = "electronics"
    accessories = "accessories"
    health = "health"
    weather = "weather"
    other = "other"


class PackingSuggestionItem(BaseModel):
    item_name: str = Field(..., min_length=1)
    category: PackingCategory = Field(..., description="Packing category for UI grouping")
    reason: str = Field(..., min_length=1)


class PackingSuggestionInput(BaseModel):
    item_name: str = Field(..., min_length=1)
    category: PackingCategory = Field(..., description="Packing category for persistence")
    reason: Optional[str] = Field(None, description="Optional explanation for recommended items")


class PackingAssistantApplyRequest(BaseModel):
    items: List[PackingSuggestionInput]


class PackingAssistantOut(BaseModel):
    items: List[PackingSuggestionItem]
    recommendations: List[str]
    weather_summary: Optional[str] = None
    season: Optional[str] = None
    destination: Optional[str] = None
    trip_duration_days: Optional[int] = None
    travelers: Optional[int] = None
    preferences_summary: Optional[str] = None
