import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date
from math import ceil
from typing import List

from app.core.dependencies import get_db, get_current_user
from app.models.trip import ItineraryDay, Trip, TripBookingStatus
from app.models.user import User, UserPreferences
from app.services.booking_service import (
    build_bus_search_url,
    build_booking_url,
    build_flight_search_url,
    build_klook_search_url,
    build_train_search_url,
)
from app.services.events_service import get_local_events
from app.services.emergency_service import get_emergency_info
from app.services.local_activities_service import get_nearby_activities
from app.services.risk_analysis_service import RiskAnalysisService
from app.schemas.trip_tools import (
    BookingLinksOut,
    BookingStatusOut,
    BookingStatusUpdate,
    BookingProvider,
    LocalActivitiesOut,
    LocalEventsOut,
    EmergencyInfoOut,
    RiskAnalysisOut,
    DayRouteEstimateOut,
    RouteEstimatesOut,
    RouteStopOut,
)
from app.services.route_service import (
    build_google_maps_directions_url,
    get_driving_route,
)
from app.services.image_service import get_moodboard_images
from app.schemas.trip_tools import MoodBoardOut
from app.schemas.trip_tools import SplitCostIn, SplitCostOut
from app.services.finance_service import split_trip_cost
from app.schemas.trip_tools import MultiCityLegIn, MultiCityLegOut
from app.models.trip import MultiCityLeg
from app.services.surprise_service import pick_surprise_destination
from app.schemas.trip_tools import SurpriseMeIn, SurpriseMeOut
from app.models.transport_status import TransportStatusTracker
from app.schemas.transport_status import TransportTrackerCreate, TransportTrackerOut
from app.services.transport_status_service import (
    ProviderNotConfigured,
    TransportProviderError,
    TransportStatusNotFound,
    apply_live_status,
    fetch_live_transport_status,
    provider_is_configured,
)

router = APIRouter(prefix="/trips", tags=["trip-tools"])


def _transport_tracker_out(
    tracker: TransportStatusTracker, alert_triggered: bool = False
) -> TransportTrackerOut:
    return TransportTrackerOut(
        id=tracker.id,
        trip_id=tracker.trip_id,
        mode=tracker.mode,
        identifier=tracker.identifier,
        travel_date=tracker.travel_date,
        alert_enabled=tracker.alert_enabled,
        status=tracker.status,
        delay_minutes=tracker.delay_minutes,
        current_location=tracker.current_location,
        origin=tracker.origin,
        destination=tracker.destination,
        scheduled_departure=tracker.scheduled_departure,
        estimated_departure=tracker.estimated_departure,
        scheduled_arrival=tracker.scheduled_arrival,
        estimated_arrival=tracker.estimated_arrival,
        provider_name=tracker.provider_name,
        provider_configured=provider_is_configured(tracker.mode),
        last_checked_at=tracker.last_checked_at,
        alert_triggered=alert_triggered,
    )


def _parse_dates(trip: Trip) -> tuple[date, date]:
    # Trip model uses start_date / end_date attributes
    return (trip.start_date, trip.end_date)


@router.get("/{trip_id}/booking-links", response_model=BookingLinksOut)
async def get_booking_links(
    trip_id: int,
    origin: str = Query(default="", max_length=120),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = user.id
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    start, end = _parse_dates(trip)
    return BookingLinksOut(
        destination=trip.destination,
        start_date=start,
        end_date=end,
        travelers=trip.travelers,
        flights=build_flight_search_url(
            trip.destination,
            start,
            end,
            travelers=trip.travelers,
            origin=origin.strip(),
        ),
        trains=build_train_search_url(),
        buses=build_bus_search_url(),
        hotels=build_booking_url(trip.destination, start, end, guests=trip.travelers),
        sightseeing=build_klook_search_url(f"{trip.destination} activities"),
    )


@router.get("/{trip_id}/booking-status", response_model=List[BookingStatusOut])
async def get_booking_statuses(
    trip_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip_result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip_result.scalar_one_or_none()
    if not trip or trip.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    result = await db.execute(
        select(TripBookingStatus)
        .where(TripBookingStatus.trip_id == trip_id)
        .order_by(TripBookingStatus.provider)
    )
    return result.scalars().all()


@router.put(
    "/{trip_id}/booking-status/{provider}",
    response_model=BookingStatusOut,
)
async def update_booking_status(
    trip_id: int,
    provider: BookingProvider,
    status_update: BookingStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip_result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip_result.scalar_one_or_none()
    if not trip or trip.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    result = await db.execute(
        select(TripBookingStatus).where(
            TripBookingStatus.trip_id == trip_id,
            TripBookingStatus.provider == provider,
        )
    )
    booking_status = result.scalar_one_or_none()
    if booking_status is None:
        booking_status = TripBookingStatus(
            trip_id=trip_id,
            provider=provider,
            status=status_update.status,
            note=status_update.note,
        )
        db.add(booking_status)
    else:
        booking_status.status = status_update.status
        booking_status.note = status_update.note

    await db.commit()
    await db.refresh(booking_status)
    return booking_status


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


@router.get("/{trip_id}/local-activities", response_model=LocalActivitiesOut)
async def get_activities(
    trip_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    try:
        activities = await get_nearby_activities(trip.destination)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    activities_with_klook_search = [
        {
            **activity,
            "klook_url": build_klook_search_url(f"{activity['name']} {trip.destination}"),
        }
        for activity in activities
    ]
    return LocalActivitiesOut(activities=activities_with_klook_search)


@router.get("/{trip_id}/route-estimates", response_model=RouteEstimatesOut)
async def get_route_estimates(
    trip_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = stmt.scalar_one_or_none()
    if not trip or trip.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    days_result = await db.execute(
        select(ItineraryDay)
        .where(ItineraryDay.trip_id == trip_id)
        .order_by(ItineraryDay.day_number)
    )
    day_estimates = []
    for day in days_result.scalars().all():
        stops = []
        for activity in day.activities or []:
            location = activity.get("location") or {}
            lat, lon = location.get("lat"), location.get("lng")
            if (
                isinstance(lat, (int, float))
                and isinstance(lon, (int, float))
                and -90 <= lat <= 90
                and -180 <= lon <= 180
            ):
                stops.append(
                    {
                        "name": location.get("name") or activity.get("title") or "Stop",
                        "lat": float(lat),
                        "lon": float(lon),
                    }
                )

        if len(stops) < 2:
            continue
        if len(stops) > 25:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Day {day.day_number} has more than 25 mapped stops",
            )

        try:
            estimate = await get_driving_route(stops)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
            ) from exc
        except RuntimeError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)
            ) from exc

        day_estimates.append(
            DayRouteEstimateOut(
                day_number=day.day_number,
                **estimate,
                recommended_duration_seconds=ceil(estimate["duration_seconds"] * 1.25),
                stops=[RouteStopOut(**stop) for stop in stops],
                google_maps_url=build_google_maps_directions_url(stops),
            )
        )

    return RouteEstimatesOut(days=day_estimates)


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
async def surprise_me(
    payload: SurpriseMeIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    preferences_result = await db.execute(
        select(UserPreferences).where(UserPreferences.user_id == current_user.id)
    )
    saved_preferences = preferences_result.scalar_one_or_none()
    preferences = None
    if saved_preferences:
        preferences = {
            "travel_style": (
                saved_preferences.travel_style.value if saved_preferences.travel_style else None
            ),
            "preferred_pace": (
                saved_preferences.preferred_pace.value if saved_preferences.preferred_pace else None
            ),
            "dietary_restrictions": (
                json.loads(saved_preferences.dietary_restrictions)
                if saved_preferences.dietary_restrictions
                else []
            ),
            "experience_preferences": (
                json.loads(saved_preferences.experience_preferences)
                if saved_preferences.experience_preferences
                else []
            ),
            "accessibility_needs": (
                json.loads(saved_preferences.accessibility_needs)
                if saved_preferences.accessibility_needs
                else []
            ),
            "preferred_transport": saved_preferences.preferred_transport,
            "sustainability_priority": saved_preferences.sustainability_priority,
        }

    result = await pick_surprise_destination(
        budget=payload.budget,
        start_date=str(payload.start_date) if payload.start_date else None,
        end_date=str(payload.end_date) if payload.end_date else None,
        interests=payload.interests,
        preferences=preferences,
    )
    return SurpriseMeOut(**result)


@router.get(
    "/{trip_id}/transport-status",
    response_model=List[TransportTrackerOut],
)
async def list_transport_status_trackers(
    trip_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip_result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip_result.scalar_one_or_none()
    if not trip or trip.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    result = await db.execute(
        select(TransportStatusTracker)
        .where(TransportStatusTracker.trip_id == trip_id)
        .order_by(TransportStatusTracker.travel_date, TransportStatusTracker.id)
    )
    return [_transport_tracker_out(item) for item in result.scalars().all()]


@router.post(
    "/{trip_id}/transport-status",
    response_model=TransportTrackerOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_transport_status_tracker(
    trip_id: int,
    payload: TransportTrackerCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip_result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip_result.scalar_one_or_none()
    if not trip or trip.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    existing_result = await db.execute(
        select(TransportStatusTracker).where(
            TransportStatusTracker.trip_id == trip_id,
            TransportStatusTracker.mode == payload.mode,
            TransportStatusTracker.identifier == payload.identifier,
            TransportStatusTracker.travel_date == payload.travel_date,
        )
    )
    tracker = existing_result.scalar_one_or_none()
    if tracker is None:
        tracker = TransportStatusTracker(
            trip_id=trip_id,
            mode=payload.mode,
            identifier=payload.identifier,
            travel_date=payload.travel_date,
            alert_enabled=payload.alert_enabled,
        )
        db.add(tracker)
        await db.commit()
        await db.refresh(tracker)
    return _transport_tracker_out(tracker)


@router.post(
    "/{trip_id}/transport-status/{tracker_id}/refresh",
    response_model=TransportTrackerOut,
)
async def refresh_transport_status_tracker(
    trip_id: int,
    tracker_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip_result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip_result.scalar_one_or_none()
    if not trip or trip.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    tracker_result = await db.execute(
        select(TransportStatusTracker).where(
            TransportStatusTracker.id == tracker_id,
            TransportStatusTracker.trip_id == trip_id,
        )
    )
    tracker = tracker_result.scalar_one_or_none()
    if tracker is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tracker not found")

    try:
        live_status = await fetch_live_transport_status(
            tracker.mode, tracker.identifier, tracker.travel_date
        )
    except ProviderNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except TransportStatusNotFound as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TransportProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    alert_triggered = apply_live_status(tracker, live_status)
    await db.commit()
    await db.refresh(tracker)
    return _transport_tracker_out(tracker, alert_triggered=alert_triggered)


@router.delete(
    "/{trip_id}/transport-status/{tracker_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_transport_status_tracker(
    trip_id: int,
    tracker_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    trip_result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = trip_result.scalar_one_or_none()
    if not trip or trip.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    tracker_result = await db.execute(
        select(TransportStatusTracker).where(
            TransportStatusTracker.id == tracker_id,
            TransportStatusTracker.trip_id == trip_id,
        )
    )
    tracker = tracker_result.scalar_one_or_none()
    if tracker is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tracker not found")
    await db.delete(tracker)
    await db.commit()
