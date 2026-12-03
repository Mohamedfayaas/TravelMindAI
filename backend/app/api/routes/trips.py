"""Trip routes: generate, CRUD, refine, export-pdf, variants."""
from __future__ import annotations

import io
import json
import logging
import re
from datetime import datetime, timezone
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.responses import StreamingResponse
from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import (
    get_cache_service,
    get_current_user,
)
from app.db.base import get_db
from app.models.trip import ItineraryDay, Trip, TripStatus
from app.models.user import User, UserPreferences
from app.models.tracking import PromptVersion, TripGeneration
from app.models.budget import BudgetAnalysis
from app.schemas.trip import (
    ItineraryDayOut,
    RefinementRequest,
    RefinementOut,
    TripCreate,
    TripDetailOut,
    TripListResponse,
    TripOut,
    VariantRequest,
    VariantSelectionRequest,
)
from app.schemas.budget import (
    BudgetOptimizationIn,
    BudgetOptimizationOut,
)
from app.services.ai_service import AIService, TokenUsage
from app.services.cache_service import CacheService
from app.services.pdf_service import PDFService
from app.services.cost_calculation_service import CostCalculationService
from app.services.budget_optimizer_service import BudgetOptimizerService

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Helpers ─────────────────────────────────────────────────────────

async def _get_user_preferences(
    db: AsyncSession, user_id: int
) -> Optional[dict]:
    """Fetch user preferences as a dict for AI personalization."""
    from sqlalchemy import select
    result = await db.execute(
        select(UserPreferences).where(UserPreferences.user_id == user_id)
    )
    prefs = result.scalar_one_or_none()
    if not prefs:
        return None
    return {
        "travel_style": prefs.travel_style.value if prefs.travel_style else None,
        "preferred_pace": prefs.preferred_pace.value if prefs.preferred_pace else None,
        "dietary_restrictions": json.loads(prefs.dietary_restrictions) if prefs.dietary_restrictions else [],
        "experience_preferences": json.loads(prefs.experience_preferences) if prefs.experience_preferences else [],
        "accessibility_needs": json.loads(prefs.accessibility_needs) if prefs.accessibility_needs else [],
        "preferred_transport": prefs.preferred_transport,
        "sustainability_priority": prefs.sustainability_priority,
    }


def _serialize_itinerary_days(days: list[ItineraryDay]) -> list[ItineraryDayOut]:
    """Convert ORM ItineraryDay objects to Pydantic schema."""
    result = []
    for day in days:
        # Parse JSON fields
        activities = day.activities if isinstance(day.activities, list) else json.loads(day.activities or "[]")
        meals = day.meal_suggestions if isinstance(day.meal_suggestions, dict) else json.loads(day.meal_suggestions or "{}")
        result.append(ItineraryDayOut(
            id=day.id,
            trip_id=day.trip_id,
            day_number=day.day_number,
            title=day.title,
            activities=activities,
            estimated_cost=day.estimated_cost,
            meal_suggestions=meals,
            location_lat=day.location_lat,
            location_lng=day.location_lng,
            location_name=day.location_name,
        ))
    return result


async def _trip_to_detail(
    trip: Trip, db: AsyncSession
) -> TripDetailOut:
    """Convert a Trip ORM object to the detailed response schema."""
    # Eager load itinerary days
    await db.refresh(trip, attribute_names=["itinerary_days"])
    itinerary = _serialize_itinerary_days(trip.itinerary_days)

    return TripDetailOut(
        id=trip.id,
        user_id=trip.user_id,
        destination=trip.destination,
        start_date=trip.start_date,
        end_date=trip.end_date,
        budget=trip.budget,
        currency_code=trip.currency_code,
        interests=trip.interests if isinstance(trip.interests, list) else json.loads(trip.interests or "[]"),
        travelers=trip.travelers,
        status=trip.status,
        created_at=trip.created_at,
        thumbnail=None,
        itinerary_days=itinerary,
    )


def _check_ownership(trip: Trip, user: User) -> None:
    if trip.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this trip",
        )


# ── Generate ────────────────────────────────────────────────────────

@router.post("/generate", response_model=TripDetailOut, status_code=status.HTTP_201_CREATED)
async def generate_trip(
    request: Request,
    data: TripCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    cache: Optional[CacheService] = Depends(get_cache_service),
):
    """Generate a new AI-powered itinerary and save it.

    Rate limited to RATE_LIMIT_TRIPS_PER_HOUR per user.
    Checks cache first for identical parameters.
    """
    # Rate limiting
    if cache:
        is_limited, retry_after = cache.is_rate_limited(
            current_user.id,
            "generate",
            settings.RATE_LIMIT_TRIPS_PER_HOUR,
        )
        if is_limited:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {retry_after} seconds.",
                headers={"Retry-After": str(retry_after)},
            )

    # Preferences change itinerary content, so they must be included in cache lookup.
    preferences = await _get_user_preferences(db, current_user.id)
    if cache:
        cached = cache.get_cached_itinerary(
            data.destination,
            str(data.start_date),
            str(data.end_date),
            data.budget,
            data.interests,
            data.travelers,
            preferences,
        )
        if cached:
            logger.info(f"Cache hit for trip generation: {data.destination}")
            # Reconstruct from cache but save as new trip
            return await _save_cached_itinerary(cached, data, current_user, db)

    # Get the active prompt version
    prompt_version_result = await db.execute(
        select(PromptVersion).where(PromptVersion.is_active == True).order_by(PromptVersion.created_at.desc())
    )
    active_prompt_version = prompt_version_result.scalars().first()

    # Call AI
    ai = AIService()
    try:
        result = await ai.generate_itinerary(
            destination=data.destination,
            start_date=data.start_date,
            end_date=data.end_date,
            budget=data.budget,
            interests=data.interests,
            travelers=data.travelers,
            preferences=preferences,
        )
    except Exception as e:
        logger.error(f"AI generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to generate itinerary: {str(e)}",
        )

    if isinstance(result, tuple) and len(result) == 2:
        response, usage = result
    else:
        response = result
        usage = TokenUsage(input_tokens=0, output_tokens=0)

    # Calculate cost
    cost_usd = CostCalculationService.calculate_cost(
        provider=ai.provider,
        model=ai.model,
        input_tokens=getattr(usage, "input_tokens", 0),
        output_tokens=getattr(usage, "output_tokens", 0),
    )

    # Save trip + days
    trip = Trip(
        user_id=current_user.id,
        destination=data.destination,
        start_date=data.start_date,
        end_date=data.end_date,
        budget=data.budget,
        interests=data.interests,
        travelers=data.travelers,
        status=TripStatus.completed,
    )
    db.add(trip)
    await db.flush()

    # Save itinerary days
    for day_data in response.days:
        day = ItineraryDay(
            trip_id=trip.id,
            day_number=day_data.day,
            title=day_data.title,
            activities=[a.model_dump() for a in day_data.activities],
            estimated_cost=day_data.estimated_cost,
            meal_suggestions=day_data.meals.model_dump() if day_data.meals else {},
            location_lat=day_data.location.lat if day_data.location else None,
            location_lng=day_data.location.lng if day_data.location else None,
            location_name=day_data.location.name if day_data.location else None,
        )
        db.add(day)

    # Create TripGeneration record for cost tracking
    trip_generation = TripGeneration(
        trip_id=trip.id,
        prompt_version_id=active_prompt_version.id if active_prompt_version else None,
        model_used=ai.model,
        tokens_used=usage.total_tokens,
        cost_usd=cost_usd,
    )
    db.add(trip_generation)

    await db.commit()
    await db.refresh(trip)

    # Cache the result
    if cache:
        cache_data = {
            "destination": data.destination,
            "start_date": str(data.start_date),
            "end_date": str(data.end_date),
            "budget": data.budget,
            "interests": data.interests,
            "travelers": data.travelers,
            "days": [d.model_dump() for d in response.days],
        }
        cache.cache_itinerary(
            data.destination,
            str(data.start_date),
            str(data.end_date),
            data.budget,
            data.interests,
            data.travelers,
            cache_data,
            preferences=preferences,
        )

    return await _trip_to_detail(trip, db)


async def _save_cached_itinerary(
    cached: dict, data: TripCreate, user: User, db: AsyncSession
) -> TripDetailOut:
    """Save a cached itinerary as a new trip."""
    trip = Trip(
        user_id=user.id,
        destination=data.destination,
        start_date=data.start_date,
        end_date=data.end_date,
        budget=data.budget,
        interests=data.interests,
        travelers=data.travelers,
        status=TripStatus.completed,
    )
    db.add(trip)
    await db.flush()

    for day_raw in cached.get("days", []):
        day = ItineraryDay(
            trip_id=trip.id,
            day_number=day_raw.get("day", 1),
            title=day_raw.get("title", ""),
            activities=day_raw.get("activities", []),
            estimated_cost=day_raw.get("estimated_cost", 0),
            meal_suggestions=day_raw.get("meals", {}),
            location_lat=day_raw.get("location", {}).get("lat") if day_raw.get("location") else None,
            location_lng=day_raw.get("location", {}).get("lng") if day_raw.get("location") else None,
            location_name=day_raw.get("location", {}).get("name") if day_raw.get("location") else None,
        )
        db.add(day)

    await db.commit()
    await db.refresh(trip)
    return await _trip_to_detail(trip, db)


# ── List ────────────────────────────────────────────────────────────

@router.get("", response_model=TripListResponse)
async def list_trips(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List current user's trips (paginated)."""
    from sqlalchemy import func

    # Get total count
    count_result = await db.execute(
        select(func.count(Trip.id)).where(Trip.user_id == current_user.id)
    )
    total = count_result.scalar() or 0

    # Get paginated trips
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Trip)
        .where(Trip.user_id == current_user.id)
        .order_by(Trip.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    trips = result.scalars().all()

    items = []
    for trip in trips:
        items.append(TripOut(
            id=trip.id,
            user_id=trip.user_id,
            destination=trip.destination,
            start_date=trip.start_date,
            end_date=trip.end_date,
            budget=trip.budget,
            currency_code=trip.currency_code,
            interests=trip.interests if isinstance(trip.interests, list) else json.loads(trip.interests or "[]"),
            travelers=trip.travelers,
            status=trip.status,
            created_at=trip.created_at,
            thumbnail=None,
        ))

    return TripListResponse(items=items, total=total, page=page, page_size=page_size)


# ── Detail ──────────────────────────────────────────────────────────

@router.get("/{trip_id}", response_model=TripDetailOut)
async def get_trip(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single trip with full itinerary. Must own the trip."""
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()

    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )

    _check_ownership(trip, current_user)
    return await _trip_to_detail(trip, db)


# ── Delete ──────────────────────────────────────────────────────────

@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trip(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a trip. Must own the trip."""
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()

    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found",
        )

    _check_ownership(trip, current_user)

    await db.delete(trip)
    await db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── Refine ──────────────────────────────────────────────────────────

@router.post("/{trip_id}/refine", response_model=RefinementOut)
async def refine_trip(
    trip_id: int,
    data: RefinementRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    cache: Optional[CacheService] = Depends(get_cache_service),
):
    """Refine a trip itinerary via AI based on natural language instruction.

    Rate limited per user.
    """
    # Rate limiting
    if cache:
        is_limited, retry_after = cache.is_rate_limited(
            current_user.id,
            "refine",
            settings.RATE_LIMIT_TRIPS_PER_HOUR,
        )
        if is_limited:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {retry_after} seconds.",
                headers={"Retry-After": str(retry_after)},
            )

    # Fetch trip
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    _check_ownership(trip, current_user)

    # Load current itinerary
    await db.refresh(trip, attribute_names=["itinerary_days"])
    current_days = trip.itinerary_days

    # Convert to AI schema
    from app.schemas.ai import AIItineraryDay, AIActivity, AIMeals, AIActivityLocation
    ai_days = []
    for d in current_days:
        activities = d.activities if isinstance(d.activities, list) else json.loads(d.activities or "[]")
        meals = d.meal_suggestions if isinstance(d.meal_suggestions, dict) else json.loads(d.meal_suggestions or "{}")

        ai_activities = []
        for a in activities:
            loc = None
            if a.get("location"):
                loc = AIActivityLocation(**a["location"])
            ai_activities.append(AIActivity(
                id=a.get("id", ""),
                time=a.get("time", ""),
                title=a.get("title", ""),
                description=a.get("description", ""),
                type=a.get("type", "sightseeing"),
                cost=a.get("cost", 0),
                location=loc,
                duration=a.get("duration", ""),
            ))

        ai_days.append(AIItineraryDay(
            day=d.day_number,
            title=d.title,
            activities=ai_activities,
            estimated_cost=d.estimated_cost,
            meals=AIMeals(**meals) if meals else AIMeals(),
            location=AIActivityLocation(
                lat=d.location_lat or 0,
                lng=d.location_lng or 0,
                name=d.location_name or trip.destination,
            ) if d.location_lat else None,
        ))

    # Fetch user preferences
    preferences = await _get_user_preferences(db, current_user.id)

    # Call AI refinement
    ai = AIService()
    try:
        refinement = await ai.refine_itinerary(
            current_itinerary=ai_days,
            user_message=data.message,
            preferences=preferences,
        )
    except Exception as e:
        logger.error(f"AI refinement failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to refine itinerary. Please try again.",
        )

    # Apply modifications
    modified_day_numbers = {d.day for d in refinement.modified_days}
    updated_days = []

    for mod_day in refinement.modified_days:
        # Find existing day or create new
        existing = next(
            (d for d in current_days if d.day_number == mod_day.day), None
        )
        if existing:
            existing.title = mod_day.title
            existing.activities = [a.model_dump() for a in mod_day.activities]
            existing.estimated_cost = mod_day.estimated_cost
            existing.meal_suggestions = mod_day.meals.model_dump() if mod_day.meals else {}
            if mod_day.location:
                existing.location_lat = mod_day.location.lat
                existing.location_lng = mod_day.location.lng
                existing.location_name = mod_day.location.name
            updated_days.append(existing)
        else:
            # New day
            new_day = ItineraryDay(
                trip_id=trip.id,
                day_number=mod_day.day,
                title=mod_day.title,
                activities=[a.model_dump() for a in mod_day.activities],
                estimated_cost=mod_day.estimated_cost,
                meal_suggestions=mod_day.meals.model_dump() if mod_day.meals else {},
                location_lat=mod_day.location.lat if mod_day.location else None,
                location_lng=mod_day.location.lng if mod_day.location else None,
                location_name=mod_day.location.name if mod_day.location else None,
            )
            db.add(new_day)
            updated_days.append(new_day)

    await db.commit()

    # Refresh to get updated IDs
    for d in updated_days:
        await db.refresh(d)

    # Return updated days
    day_outs = _serialize_itinerary_days(updated_days)
    return RefinementOut(updated_days=day_outs, summary=refinement.summary)


# ── Export PDF ──────────────────────────────────────────────────────

@router.get("/{trip_id}/export-pdf")
async def export_pdf(
    trip_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate and download a PDF of the trip itinerary."""
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    _check_ownership(trip, current_user)

    await db.refresh(trip, attribute_names=["itinerary_days"])
    detail = await _trip_to_detail(trip, db)

    # Generate PDF
    pdf_service = PDFService()
    try:
        pdf_bytes = pdf_service.generate_itinerary_pdf(detail)
    except Exception as e:
        logger.error(f"PDF generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate PDF",
        )

    destination_slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", trip.destination).strip("-_").lower()
    filename = f"itinerary-{destination_slug or 'trip'}-{trip.id}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Generate Variants ───────────────────────────────────────────────

@router.post("/generate-variants")
async def generate_variants(
    data: VariantRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate 3 itinerary variants (Budget / Mid-Range / Luxury) without saving.

    NOT rate limited (no DB writes, read-only AI call).
    """
    preferences = await _get_user_preferences(db, current_user.id)

    ai = AIService()
    try:
        variants_response = await ai.generate_variants(
            destination=data.destination,
            start_date=data.start_date,
            end_date=data.end_date,
            budget=data.budget,
            interests=data.interests,
            travelers=data.travelers,
            preferences=preferences,
        )
    except Exception as e:
        logger.error(f"Variant generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to generate variants. Please try again.",
        )

    # Convert to frontend-friendly format
    result = []
    for v in variants_response.variants:
        days_out = []
        for d in v.days:
            days_out.append({
                "day_number": d.day,
                "title": d.title,
                "activities": [a.model_dump() for a in d.activities],
                "estimated_cost": d.estimated_cost,
                "meal_suggestions": d.meals.model_dump() if d.meals else {},
                "location_lat": d.location.lat if d.location else None,
                "location_lng": d.location.lng if d.location else None,
                "location_name": d.location.name if d.location else None,
            })
        result.append({
            "id": f"variant-{v.tier_name.lower().replace(' ', '-')}",
            "name": v.tier_name,
            "total_cost": v.total_cost_estimate,
            "highlights": v.highlights,
            "days": days_out,
        })

    return {"variants": result}


# ── Save Variant ────────────────────────────────────────────────────

@router.post("/save-variant", response_model=TripDetailOut, status_code=status.HTTP_201_CREATED)
async def save_variant(
    data: VariantSelectionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save a chosen variant as a real trip."""
    trip = Trip(
        user_id=current_user.id,
        destination=data.destination,
        start_date=data.start_date,
        end_date=data.end_date,
        budget=data.budget,
        interests=data.interests,
        travelers=data.travelers,
        status=TripStatus.completed,
    )
    db.add(trip)
    await db.flush()

    for day_raw in data.variant_days:
        day = ItineraryDay(
            trip_id=trip.id,
            day_number=day_raw.day_number,
            title=day_raw.title,
            activities=day_raw.activities,
            estimated_cost=day_raw.estimated_cost,
            meal_suggestions=day_raw.meal_suggestions,
        )
        db.add(day)

    await db.commit()
    await db.refresh(trip)
    return await _trip_to_detail(trip, db)


# ── Optimize Budget ─────────────────────────────────────────────────

@router.post(
    "/{trip_id}/optimize-budget",
    response_model=BudgetOptimizationOut,
    status_code=status.HTTP_200_OK,
    summary="Generate budget optimization recommendations",
    description="Analyze a trip's itinerary and provide AI-driven budget optimization suggestions."
)
async def optimize_budget(
    trip_id: int,
    data: BudgetOptimizationIn,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate budget optimization recommendations for a trip.
    
    Analyzes the trip's itinerary, calculates potential savings, and returns
    personalized optimization strategies based on cost breakdowns.
    """
    # Verify trip exists and user owns it
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if not trip:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found"
        )
    _check_ownership(trip, current_user)

    # Fetch itinerary days
    days_result = await db.execute(
        select(ItineraryDay)
        .where(ItineraryDay.trip_id == trip_id)
        .order_by(ItineraryDay.day_number)
    )
    days = list(days_result.scalars().all())

    if not days:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trip has no itinerary days to optimize"
        )

    # Use existing BudgetOptimizerService to analyze
    service = BudgetOptimizerService()
    analysis = service.analyze_trip_budget(trip=trip, itinerary_days=days)

    # Calculate optimization metrics
    original_budget = trip.budget or 0
    projected_cost = analysis.get("projected_total_cost", 0)
    
    # Estimate potential savings based on recommendations
    recommendation_savings = sum(
        rec.get("estimated_savings", 0)
        for rec in analysis.get("ai_recommendations", [])
    )
    potential_savings = max(0, min(recommendation_savings, projected_cost - original_budget))
    
    # Calculate optimization score (0-100)
    if original_budget > 0:
        over_budget_ratio = max(0, (projected_cost - original_budget) / original_budget)
        optimization_score = max(0, min(100, int(100 - (over_budget_ratio * 50))))
    else:
        optimization_score = 50

    # Build response
    response_data = {
        "trip_id": trip_id,
        "original_budget": original_budget,
        "optimized_budget": original_budget + potential_savings,
        "recommended_adjustments": analysis.get("ai_recommendations", []),
        "potential_savings": potential_savings,
        "optimization_score": optimization_score,
        "summary": f"Found ${potential_savings} in potential savings opportunities. "
                  f"Budget optimization score: {optimization_score}/100"
    }

    # Persist analysis record for audit trail
    try:
        normalized = {
            "original_budget": original_budget,
            "optimized_budget": response_data["optimized_budget"],
            "potential_savings": potential_savings,
            "optimization_score": optimization_score,
        }
        stmt = insert(BudgetAnalysis).values(
            trip_id=trip.id,
            user_id=current_user.id,
            raw_result=response_data,
            normalized_result=normalized,
            summary=response_data.get("summary"),
        )
        await db.execute(stmt)
        await db.commit()
    except Exception as e:
        logger.warning(f"Failed to persist budget optimization record: {e}")
        # Do not fail the request if persistence fails

    return BudgetOptimizationOut(**response_data)
