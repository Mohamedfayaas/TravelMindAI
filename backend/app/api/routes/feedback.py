from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, get_current_user
from app.models.feedback import DayFeedback
from app.models.trip import ItineraryDay, Trip
from app.models.user import User
from app.schemas.feedback import DayFeedbackCreate, DayFeedbackOut, DayFeedbackResponse

router = APIRouter(prefix="/trips", tags=["feedback"])


@router.post(
    "/{trip_id}/days/{day_id}/feedback",
    response_model=DayFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_day_feedback(
    trip_id: int,
    day_id: int,
    feedback: DayFeedbackCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit feedback (thumbs up/down) for a specific itinerary day."""

    # Verify trip ownership
    user_id = user.id
    trip = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to feedback on this trip",
        )

    day_result = await db.execute(
        select(ItineraryDay).where(
            ItineraryDay.id == day_id,
            ItineraryDay.trip_id == trip_id,
        )
    )
    if day_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Itinerary day not found")

    # Verify existing feedback belongs to this user and day
    stmt = select(DayFeedback).where(
        and_(
            DayFeedback.itinerary_day_id == day_id,
            DayFeedback.user_id == user_id,
        )
    )
    existing = await db.execute(stmt)
    existing = existing.scalar_one_or_none()

    if existing:
        existing.rating = feedback.rating
        await db.commit()
        await db.refresh(existing)
        return DayFeedbackResponse(
            message="Feedback updated",
            feedback=DayFeedbackOut.model_validate(existing),
        )

    new_feedback = DayFeedback(
        itinerary_day_id=day_id,
        user_id=user_id,
        rating=feedback.rating,
    )
    db.add(new_feedback)
    await db.commit()
    await db.refresh(new_feedback)
    return DayFeedbackResponse(
        message="Feedback submitted",
        feedback=DayFeedbackOut.model_validate(new_feedback),
    )


@router.get("/{trip_id}/feedback")
async def get_trip_feedback(
    trip_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all feedback for a trip (only if user owns trip)."""

    user_id = user.id
    # Verify trip ownership
    trip = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view feedback for this trip",
        )

    stmt = (
        select(DayFeedback)
        .join(ItineraryDay, DayFeedback.itinerary_day_id == ItineraryDay.id)
        .where(ItineraryDay.trip_id == trip_id, DayFeedback.user_id == user_id)
    )
    result = await db.execute(stmt)
    feedbacks = result.scalars().all()

    return {
        "trip_id": trip_id,
        "feedbacks": [DayFeedbackOut.model_validate(f) for f in feedbacks],
    }


@router.delete(
    "/{trip_id}/days/{day_id}/feedback",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_day_feedback(
    trip_id: int,
    day_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete feedback for a specific day."""

    user_id = user.id
    # Verify trip ownership
    trip = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete feedback on this trip",
        )

    # Find and delete feedback
    stmt = select(DayFeedback).where(
        and_(
            DayFeedback.itinerary_day_id == day_id,
            DayFeedback.user_id == user_id,
        )
    )
    result = await db.execute(stmt)
    feedback = result.scalar_one_or_none()

    if not feedback:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feedback not found",
        )

    await db.delete(feedback)
    await db.commit()
