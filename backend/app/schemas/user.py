"""Pydantic schemas for User and UserPreferences."""
from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import PreferredPace, TravelStyle

ExperiencePreference = Literal[
    "local_food", "nature", "history", "architecture", "photography",
    "hidden_gems", "wellness", "nightlife", "shopping",
]
AccessibilityNeed = Literal[
    "low_walking", "step_free", "wheelchair_accessible",
    "sensory_friendly", "senior_friendly", "family_friendly",
]
PreferredTransport = Literal[
    "public_transit", "walking", "rideshare", "rental_car", "cycling", "mixed",
]


# ── Shared ──────────────────────────────────────────────────────────

class UserPreferencesBase(BaseModel):
    dietary_restrictions: List[str] = Field(default_factory=list)
    travel_style: Optional[TravelStyle] = None
    preferred_pace: Optional[PreferredPace] = None
    experience_preferences: List[ExperiencePreference] = Field(default_factory=list)
    accessibility_needs: List[AccessibilityNeed] = Field(default_factory=list)
    preferred_transport: PreferredTransport = "public_transit"
    sustainability_priority: bool = False


class UserPreferencesCreate(UserPreferencesBase):
    pass


class UserPreferencesUpdate(BaseModel):
    dietary_restrictions: Optional[List[str]] = None
    travel_style: Optional[TravelStyle] = None
    preferred_pace: Optional[PreferredPace] = None
    experience_preferences: Optional[List[ExperiencePreference]] = Field(default=None, max_length=9)
    accessibility_needs: Optional[List[AccessibilityNeed]] = Field(default=None, max_length=6)
    preferred_transport: Optional[PreferredTransport] = None
    sustainability_priority: Optional[bool] = None


class UserPreferencesOut(UserPreferencesBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    updated_at: datetime


# ── User ────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(UserBase):
    password: str


class EmailIn(UserBase):
    pass


class UserOut(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str = "user"
    is_email_verified: bool = True
    created_at: datetime


class UserWithPreferences(UserOut):
    preferences: Optional[UserPreferencesOut] = None


# ── Token ───────────────────────────────────────────────────────────

class TokenOut(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class AuthActionResponse(BaseModel):
    message: str
    debug_action_url: Optional[str] = None


class AuthActionTokenIn(BaseModel):
    token: str = Field(..., min_length=32, max_length=256)


class PasswordResetConfirmIn(AuthActionTokenIn):
    password: str = Field(..., min_length=8, max_length=128)


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    type: Optional[str] = None
