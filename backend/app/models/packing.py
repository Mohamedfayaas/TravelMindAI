"""Packing checklist model."""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PackingItem(Base):
    """Item in a trip's packing checklist."""

    __tablename__ = "packing_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, default="other"
    )  # clothing, toiletries, documents, electronics, other
    is_checked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_ai_suggested: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )  # True if suggested by AI, False if user-added
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    trip = relationship("Trip")
