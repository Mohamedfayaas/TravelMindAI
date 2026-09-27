"""Pydantic schemas for collaborative trip planning."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.collaboration import TripCollaboratorRole


class CollaboratorInviteRequest(BaseModel):
    email: EmailStr
    role: TripCollaboratorRole = Field(default=TripCollaboratorRole.viewer)


class CollaboratorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    email: EmailStr
    role: TripCollaboratorRole
    is_active: bool
    added_at: datetime


class CollaborationCommentCreate(BaseModel):
    @field_validator("message", mode="before")
    @classmethod
    def normalize_message(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return value.strip()
        return value

    message: str = Field(..., min_length=1, max_length=1000)
    itinerary_day_id: Optional[int] = None


class CollaborationCommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    user_id: int
    user_email: EmailStr
    itinerary_day_id: Optional[int] = None
    message: str
    created_at: datetime


class SharedExpenseCreate(BaseModel):
    description: str = Field(..., min_length=1, max_length=255)
    amount: int = Field(..., ge=1)
    split_with: Optional[List[int]] = Field(default_factory=list)


class SharedExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    description: str
    amount: int
    paid_by_user_id: Optional[int] = None
    paid_by_user_email: Optional[EmailStr] = None
    split_with: List[int]
    per_person_share: float
    created_at: datetime


class ActivitySuggestionCreate(BaseModel):
    activity_title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1, max_length=1000)
    estimated_cost: int = Field(default=0, ge=0)
    activity_type: str = Field(..., min_length=1, max_length=50)
    itinerary_day_id: int = Field(...)
    reason_for_suggestion: Optional[str] = Field(None, max_length=1000)


class ActivityVoteIn(BaseModel):
    vote_value: int = Field(..., ge=-1, le=1)  # -1 for skip, 0 for neutral, 1 for support


class ActivityVoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    suggestion_id: int
    user_id: int
    vote_value: int
    created_at: datetime


class ActivitySuggestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    itinerary_day_id: int
    suggested_by_user_id: int
    suggested_by_email: EmailStr
    activity_title: str
    description: str
    estimated_cost: int
    activity_type: str
    reason_for_suggestion: Optional[str] = None
    created_at: datetime
    vote_count: int = 0  # Computed field for aggregate vote count
    support_votes: int = 0  # Count of +1 votes
    skip_votes: int = 0  # Count of -1 votes
    user_vote: Optional[int] = None  # Current user's vote (-1, 0, 1, or None)
