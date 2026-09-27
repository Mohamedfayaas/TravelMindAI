"""Models for collaborative trip planning: collaborators, comments, and shared expenses."""
from __future__ import annotations

from datetime import datetime, timezone
import enum
from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TripCollaboratorRole(str, enum.Enum):
    viewer = "viewer"
    editor = "editor"


class TripCollaborator(Base):
    """A user who is invited to collaborate on a trip."""

    __tablename__ = "trip_collaborators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[TripCollaboratorRole] = mapped_column(
        Enum(TripCollaboratorRole, name="trip_collaborator_role_enum"),
        default=TripCollaboratorRole.viewer,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    trip = relationship("Trip", back_populates="collaborators")
    user = relationship("User", back_populates="collaborations")


class CollaborationComment(Base):
    """Comment threads for collaborative trip planning."""

    __tablename__ = "collaboration_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    itinerary_day_id: Mapped[int | None] = mapped_column(
        ForeignKey("itinerary_days.id", ondelete="CASCADE"), nullable=True, index=True
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    trip = relationship("Trip", back_populates="comments")
    user = relationship("User")


class SharedExpense(Base):
    """An expense added by a collaborator with optional split information."""

    __tablename__ = "shared_expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    paid_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    split_with: Mapped[list[int]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    trip = relationship("Trip", back_populates="expenses")
    paid_by = relationship("User")


class ActivitySuggestion(Base):
    """Alternative activity suggestions proposed by collaborators for collaborative planning."""

    __tablename__ = "activity_suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    itinerary_day_id: Mapped[int] = mapped_column(
        ForeignKey("itinerary_days.id", ondelete="CASCADE"), nullable=False, index=True
    )
    suggested_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    activity_title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_cost: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    activity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    reason_for_suggestion: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    trip = relationship("Trip")
    itinerary_day = relationship("ItineraryDay")
    suggested_by = relationship("User")
    votes: Mapped[list["ActivityVote"]] = relationship(
        "ActivityVote",
        back_populates="suggestion",
        cascade="all, delete-orphan",
    )


class ActivityVote(Base):
    """Vote on an activity suggestion (upvote/downvote or support/skip)."""

    __tablename__ = "activity_votes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    suggestion_id: Mapped[int] = mapped_column(
        ForeignKey("activity_suggestions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vote_value: Mapped[int] = mapped_column(Integer, nullable=False)  # 1 for support, -1 for skip, 0 for neutral
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    suggestion = relationship("ActivitySuggestion", back_populates="votes")
    user = relationship("User")
