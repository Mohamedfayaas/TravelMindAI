"""Admin analytics models: track admin usage metrics, trip metrics, and user activity.
"""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Float, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class AdminAnalytics(Base):
    __tablename__ = "admin_analytics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type: Mapped[str] = mapped_column(String(50), nullable=False)  # view_dashboard, export_data, manage_user, etc.
    action_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )
    resource_type: Mapped[str | None] = mapped_column(String(50), nullable=True)  # trip, user, error_log, etc.
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    details_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    admin = relationship("User")


class TripUsageMetrics(Base):
    __tablename__ = "trip_usage_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Metrics
    itinerary_updates: Mapped[int] = mapped_column(Integer, default=0)
    refinement_count: Mapped[int] = mapped_column(Integer, default=0)
    collaborator_count: Mapped[int] = mapped_column(Integer, default=0)
    shared_count: Mapped[int] = mapped_column(Integer, default=0)
    activity_suggestions_count: Mapped[int] = mapped_column(Integer, default=0)
    voting_participation: Mapped[int] = mapped_column(Integer, default=0)
    budget_optimizations: Mapped[int] = mapped_column(Integer, default=0)
    
    # Engagement metrics
    ai_requests_count: Mapped[int] = mapped_column(Integer, default=0)
    ai_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    days_since_creation: Mapped[int] = mapped_column(Integer, default=0)
    engagement_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    # Relationships
    trip = relationship("Trip")
    user = relationship("User")


class UserActivity(Base):
    __tablename__ = "user_activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Activity tracking
    total_trips_created: Mapped[int] = mapped_column(Integer, default=0)
    total_trips_shared: Mapped[int] = mapped_column(Integer, default=0)
    total_collaborations: Mapped[int] = mapped_column(Integer, default=0)
    total_ai_requests: Mapped[int] = mapped_column(Integer, default=0)
    total_ai_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Behavioral metrics
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_trip_created: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Retention metrics
    days_since_signup: Mapped[int] = mapped_column(Integer, default=0)
    days_since_last_activity: Mapped[int] = mapped_column(Integer, default=0)
    user_quality_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100
    
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    # Relationships
    user = relationship("User")
