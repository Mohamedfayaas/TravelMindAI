"""User and UserPreferences ORM models."""
from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TravelStyle(str, enum.Enum):
    budget = "budget"
    luxury = "luxury"
    adventure = "adventure"
    relaxed = "relaxed"


class PreferredPace(str, enum.Enum):
    relaxed = "relaxed"
    moderate = "moderate"
    packed = "packed"


class User(Base):
    """Application user account."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    class Role(str, enum.Enum):
        user = "user"
        admin = "admin"

    role: Mapped[Role] = mapped_column(
        Enum(Role, name="user_role_enum"), default=Role.user, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    trips: Mapped[list["Trip"]] = relationship(
        "Trip", back_populates="user", cascade="all, delete-orphan"
    )
    collaborations: Mapped[list["TripCollaborator"]] = relationship(
        "TripCollaborator", back_populates="user", cascade="all, delete-orphan"
    )
    preferences: Mapped["UserPreferences"] = relationship(
        "UserPreferences", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class UserPreferences(Base):
    """User travel preferences used to personalize AI prompts."""

    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    dietary_restrictions: Mapped[str] = mapped_column(
        String(500), default="[]", nullable=False
    )  # JSON-encoded list
    travel_style: Mapped[TravelStyle | None] = mapped_column(
        Enum(TravelStyle, name="travel_style_enum"), nullable=True
    )
    preferred_pace: Mapped[PreferredPace | None] = mapped_column(
        Enum(PreferredPace, name="preferred_pace_enum"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    user: Mapped[User] = relationship("User", back_populates="preferences")
