"""Pydantic schemas for User and UserPreferences."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import PreferredPace, TravelStyle


# ── Shared ──────────────────────────────────────────────────────────

class UserPreferencesBase(BaseModel):
    dietary_restrictions: List[str] = Field(default_factory=list)
    travel_style: Optional[TravelStyle] = None
    preferred_pace: Optional[PreferredPace] = None


class UserPreferencesCreate(UserPreferencesBase):
    pass


class UserPreferencesUpdate(BaseModel):
    dietary_restrictions: Optional[List[str]] = None
    travel_style: Optional[TravelStyle] = None
    preferred_pace: Optional[PreferredPace] = None


class UserPreferencesOut(UserPreferencesBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    updated_at: datetime


# ── User ────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=4, max_length=128)


class UserLogin(UserBase):
    password: str


class UserOut(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str = "user"
    created_at: datetime


class UserWithPreferences(UserOut):
    preferences: Optional[UserPreferencesOut] = None


# ── Token ───────────────────────────────────────────────────────────

class TokenOut(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    type: Optional[str] = None
