from datetime import datetime
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DayFeedback(Base):
    """User feedback (thumbs up/down) for specific itinerary days."""

    __tablename__ = "day_feedbacks"

    id: Mapped[int] = mapped_column(primary_key=True)
    itinerary_day_id: Mapped[int] = mapped_column(
        ForeignKey("itinerary_days.id", ondelete="CASCADE")
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    rating: Mapped[str]  # "thumbs_up" | "thumbs_down"
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
