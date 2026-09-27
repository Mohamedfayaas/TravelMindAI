from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class DayFeedbackCreate(BaseModel):
    rating: str = Field(..., min_length=1, max_length=20)

    @field_validator("rating")
    @classmethod
    def validate_rating(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"thumbs_up", "thumbs_down"}:
            raise ValueError("rating must be 'thumbs_up' or 'thumbs_down'")
        return normalized


class DayFeedbackOut(BaseModel):
    id: int
    itinerary_day_id: int
    user_id: int
    rating: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DayFeedbackResponse(BaseModel):
    message: str
    feedback: DayFeedbackOut
