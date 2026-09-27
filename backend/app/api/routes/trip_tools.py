from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date
from typing import List

from app.core.dependencies import get_db, get_current_user
from app.models.trip import Trip
from app.models.user import User
from app.services.booking_service import build_skyscanner_url, build_booking_url
from app.services.events_service import get_local_events
from app.services.emergency_service import get_emergency_info
from app.services.risk_analysis_service import RiskAnalysisService
from app.schemas.trip_tools import BookingLinksOut, LocalEventsOut, EmergencyInfoOut, RiskAnalysisOut
from app.services.image_service import get_moodboard_images
from app.schemas.trip_tools import MoodBoardOut
from app.schemas.trip_tools import SplitCostIn, SplitCostOut
from app.services.finance_service import split_trip_cost
from app.schemas.trip_tools import MultiCityLegIn, MultiCityLegOut
from app.models.trip import MultiCityLeg
from app.services.surprise_service import pick_surprise_destination
from app.schemas.trip_tools import SurpriseMeIn, SurpriseMeOut

router = APIRouter(prefix="/trips", tags=["trip-tools"])


def _parse_dates(trip: Trip) -> tuple[date, date]:
    # Trip model uses start_date / end_date attributes
    return (trip.start_date, trip.end_date)


@router.get("/{trip_id}/booking-links", response_model=BookingLinksOut)
async def get_booking_links(
    trip_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    start, end = _parse_dates(trip)
    skyscanner = build_skyscanner_url(trip.destination, start, end, travelers=trip.travelers)
    booking = build_booking_url(trip.destination, start, end, guests=trip.travelers)

    return BookingLinksOut(skyscanner=skyscanner, booking=booking)


@router.get("/{trip_id}/local-events", response_model=LocalEventsOut)
async def get_events(
    trip_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    start, end = _parse_dates(trip)
    events = get_local_events(trip.destination, start, end)
    # Convert dates to date objects for Pydantic model
    def _normalize(ev):
        return {"id": ev["id"], "title": ev["title"], "date": ev["date"], "venue": ev.get("venue", "")}

    return LocalEventsOut(events=[_normalize(e) for e in events])


@router.get("/{trip_id}/emergency-info", response_model=EmergencyInfoOut)
async def get_emergency(
    trip_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    # Try extract country from trip.destination (naive)
    country = trip.destination.split(",")[-1].strip() if "," in trip.destination else trip.destination
    info = get_emergency_info(country)
    return EmergencyInfoOut(**info)


@router.get("/{trip_id}/risk-analysis", response_model=RiskAnalysisOut)
async def get_risk_analysis(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = current_user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    preferences = None
    if current_user.preferences:
        preferences = {
            "travel_style": current_user.preferences.travel_style.value if current_user.preferences.travel_style else None,
            "preferred_pace": current_user.preferences.preferred_pace.value if current_user.preferences.preferred_pace else None,
            "dietary_restrictions": [],
        }
        if current_user.preferences.dietary_restrictions:
            try:
                import json

                preferences["dietary_restrictions"] = json.loads(current_user.preferences.dietary_restrictions)
            except Exception:
                preferences["dietary_restrictions"] = []

    service = RiskAnalysisService()
    # Use async version to include weather and air quality data
    analysis = await service.analyze_trip_risk_async(trip=trip, preferences=preferences)
    return RiskAnalysisOut(**analysis)



@router.get("/{trip_id}/mood-board", response_model=MoodBoardOut)
async def get_mood_board(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = current_user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    images = get_moodboard_images(trip.destination, limit=6)
    return MoodBoardOut(images=images)


@router.post("/{trip_id}/split-cost", response_model=SplitCostOut)
async def split_cost(
    trip_id: int,
    payload: SplitCostIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = current_user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    result = split_trip_cost(trip, travelers=payload.travelers)
    return SplitCostOut(**result)


@router.post("/{trip_id}/legs", response_model=MultiCityLegOut)
async def add_leg(
    trip_id: int,
    payload: MultiCityLegIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = current_user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    leg = MultiCityLeg(
        trip_id=trip_id,
        city_name=payload.city_name,
        leg_order=payload.leg_order,
        arrival_date=payload.arrival_date,
        departure_date=payload.departure_date,
        transit_notes=payload.transit_notes,
    )
    db.add(leg)
    await db.commit()
    await db.refresh(leg)
    return MultiCityLegOut.from_orm(leg)


@router.get("/{trip_id}/legs", response_model=List[MultiCityLegOut])
async def list_legs(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = current_user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    stmt2 = await db.execute(select(MultiCityLeg).where(MultiCityLeg.trip_id == trip_id).order_by(MultiCityLeg.leg_order))
    results = stmt2.scalars().all()
    return [MultiCityLegOut.from_orm(r) for r in results]


@router.post("/surprise-me", response_model=SurpriseMeOut)
async def surprise_me(payload: SurpriseMeIn, current_user: User = Depends(get_current_user)):
    result = await pick_surprise_destination(budget=payload.budget, start_date=str(payload.start_date) if payload.start_date else None, end_date=str(payload.end_date) if payload.end_date else None, interests=payload.interests)
    return SurpriseMeOut(**result)
