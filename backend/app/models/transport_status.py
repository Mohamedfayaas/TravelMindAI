"""Transport status trackers attached to trips."""
from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TransportStatusTracker(Base):
    __tablename__ = "transport_status_trackers"
    __table_args__ = (
        UniqueConstraint(
            "trip_id",
            "mode",
            "identifier",
            "travel_date",
            name="uq_transport_tracker_trip_mode_identifier_date",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trip_id: Mapped[int] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mode: Mapped[str] = mapped_column(String(10), nullable=False)
    identifier: Mapped[str] = mapped_column(String(20), nullable=False)
    travel_date: Mapped[date] = mapped_column(Date, nullable=False)
    alert_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str | None] = mapped_column(String(80), nullable=True)
    delay_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    origin: Mapped[str | None] = mapped_column(String(255), nullable=True)
    destination: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scheduled_departure: Mapped[str | None] = mapped_column(String(80), nullable=True)
    estimated_departure: Mapped[str | None] = mapped_column(String(80), nullable=True)
    scheduled_arrival: Mapped[str | None] = mapped_column(String(80), nullable=True)
    estimated_arrival: Mapped[str | None] = mapped_column(String(80), nullable=True)
    provider_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_alert_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
