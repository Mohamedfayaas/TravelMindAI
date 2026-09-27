"""Trip and ItineraryDay ORM models."""
from __future__ import annotations

import enum
from datetime import date, datetime, timezone

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TripStatus(str, enum.Enum):
    generating = "generating"
    completed = "completed"
    failed = "failed"


class ActivityType(str, enum.Enum):
    sightseeing = "sightseeing"
    food = "food"
    adventure = "adventure"
    relaxation = "relaxation"
    culture = "culture"
    shopping = "shopping"
    nightlife = "nightlife"
    transit = "transit"


class Trip(Base):
    """A planned trip with destination, dates, and budget."""

    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    destination: Mapped[str] = mapped_column(String(255), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    budget: Mapped[int] = mapped_column(Integer, nullable=False)
    interests: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    travelers: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[TripStatus] = mapped_column(
        Enum(TripStatus, name="trip_status_enum"),
        default=TripStatus.generating,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="trips")
    itinerary_days: Mapped[list["ItineraryDay"]] = relationship(
        "ItineraryDay", back_populates="trip", cascade="all, delete-orphan", order_by="ItineraryDay.day_number"
    )
    refinement_logs: Mapped[list["RefinementLog"]] = relationship(
        "RefinementLog", back_populates="trip", cascade="all, delete-orphan", order_by="RefinementLog.created_at"
    )
    collaborators: Mapped[list["TripCollaborator"]] = relationship(
        "TripCollaborator",
        back_populates="trip",
        cascade="all, delete-orphan",
        order_by="TripCollaborator.added_at",
    )
    comments: Mapped[list["CollaborationComment"]] = relationship(
        "CollaborationComment",
        back_populates="trip",
        cascade="all, delete-orphan",
        order_by="CollaborationComment.created_at",
    )
    expenses: Mapped[list["SharedExpense"]] = relationship(
        "SharedExpense",
        back_populates="trip",
        cascade="all, delete-orphan",
        order_by="SharedExpense.created_at",
    )
    activity_suggestions: Mapped[list["ActivitySuggestion"]] = relationship(
        "ActivitySuggestion",
        cascade="all, delete-orphan",
        order_by="ActivitySuggestion.created_at",
        overlaps="trip",
    )


class MultiCityLeg(Base):
    """Represent a leg within a multi-city trip."""

    __tablename__ = "multi_city_legs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    city_name: Mapped[str] = mapped_column(String(255), nullable=False)
    leg_order: Mapped[int] = mapped_column(Integer, nullable=False)
    arrival_date: Mapped[date] = mapped_column(Date, nullable=False)
    departure_date: Mapped[date] = mapped_column(Date, nullable=False)
    transit_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    trip = relationship("Trip")


class ItineraryDay(Base):
    """A single day within a trip itinerary."""

    __tablename__ = "itinerary_days"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    activities: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    estimated_cost: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    meal_suggestions: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    location_lat: Mapped[float | None] = mapped_column(nullable=True)
    location_lng: Mapped[float | None] = mapped_column(nullable=True)
    location_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Relationships
    trip: Mapped[Trip] = relationship("Trip", back_populates="itinerary_days")


class RefinementLog(Base):
    """Log of AI refinements made to a trip."""

    __tablename__ = "refinement_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_message: Mapped[str] = mapped_column(Text, nullable=False)
    ai_response_summary: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    trip: Mapped[Trip] = relationship("Trip", back_populates="refinement_logs")
