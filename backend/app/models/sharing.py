"""Sharing models: SharedTrip for public read-only trip links."""
from __future__ import annotations

import secrets
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Boolean, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class SharedTrip(Base):
    """Public shareable link for a trip.
    
    Allows read-only access to a trip without authentication.
    Anyone with the share_token can view the trip.
    """
    __tablename__ = "shared_trips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    share_token: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    view_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    trip = relationship("Trip")

    @staticmethod
    def generate_share_token() -> str:
        """Generate a secure, unique share token."""
        return secrets.token_urlsafe(48)
