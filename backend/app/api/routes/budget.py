"""Budget optimizer routes."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.db.base import get_db
from app.models.trip import ItineraryDay, Trip
from app.models.user import User
from app.schemas.budget import BudgetAnalysisOut
from app.services.budget_optimizer_service import BudgetOptimizerService
from app.models.budget import BudgetAnalysis
from sqlalchemy import insert

router = APIRouter(tags=["budget"])


@router.get(
    "/{trip_id}",
    response_model=BudgetAnalysisOut,
    summary="Analyze a trip budget",
    description="Return AI-driven budget analysis, recommendations, and daily spending predictions for a trip.",
)
async def analyze_trip_budget(
    trip_id: int = Path(..., gt=0, description="Unique trip identifier"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Analyze a trip budget and return optimization insights."""
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if not trip:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found")
    if trip.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this trip")

    days_result = await db.execute(select(ItineraryDay).where(ItineraryDay.trip_id == trip_id).order_by(ItineraryDay.day_number))
    days = list(days_result.scalars().all())

    service = BudgetOptimizerService()
    analysis = service.analyze_trip_budget(trip=trip, itinerary_days=days)

    # Persist analysis as a best-effort record for auditing
    try:
        normalized = {
            "budget_score": analysis.get("budget_score"),
            "budget_status": analysis.get("budget_status"),
            "projected_total_cost": analysis.get("projected_total_cost"),
        }
        stmt = insert(BudgetAnalysis).values(
            trip_id=trip.id,
            user_id=current_user.id if current_user else None,
            raw_result=analysis,
            normalized_result=normalized,
            summary=analysis.get("summary"),
        )
        await db.execute(stmt)
        await db.commit()
    except Exception:
        # Do not fail the request if persistence fails; log and continue
        pass

    return BudgetAnalysisOut(**analysis)
