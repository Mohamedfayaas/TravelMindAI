"""WebSocket routes for real-time trip generation streaming."""
from __future__ import annotations

import json
import logging
from datetime import date
from typing import Optional

from fastapi import (
    APIRouter,
    WebSocket,
    WebSocketDisconnect,
    Query,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, get_cache_service
from app.core.security import decode_access_token
from app.services.streaming_service import StreamingItineraryService
from app.services.cost_calculation_service import CostCalculationService
from app.models.trip import Trip, TripStatus, ItineraryDay
from app.models.collaboration import TripCollaborator
from app.models.tracking import PromptVersion, TripGeneration
from app.schemas.trip import TripCreate
from app.db.base import AsyncSessionLocal
from app.services.collaboration_manager import collaboration_manager
from sqlalchemy import select

logger = logging.getLogger(__name__)
router = APIRouter()


async def _mark_trip_failed_if_generating(trip_id: int) -> None:
    async with AsyncSessionLocal() as db:
        trip = await db.get(Trip, trip_id)
        if trip is not None and trip.status == TripStatus.generating:
            trip.status = TripStatus.failed
            await db.commit()


async def get_authenticated_user_id(token: str):
    """Extract and validate JWT token from WebSocket query param.
    
    Args:
        token: JWT token from query parameter
        
    Returns:
        user_id (int)
        
    Raises:
        ValueError: if token is invalid
    """
    payload = decode_access_token(token)
    if payload is None:
        raise ValueError("Invalid or expired token")
    
    user_id = payload.get("sub")
    if not user_id:
        raise ValueError("Invalid token payload")
    
    return int(user_id)


async def _get_user_preferences(db: AsyncSession, user_id: int) -> Optional[dict]:
    """Fetch user preferences as a dict for AI personalization."""
    from app.models.user import UserPreferences
    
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


@router.websocket("/trips/{trip_id}/collaboration")
async def collaboration_events(
    websocket: WebSocket,
    trip_id: int,
    token: str = Query(...),
):
    await websocket.accept()

    try:
        user_id = await get_authenticated_user_id(token)
    except ValueError as exc:
        await websocket.send_json({"type": "error", "error": str(exc)})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Trip).where(Trip.id == trip_id))
        trip = result.scalar_one_or_none()
        authorized = trip is not None and trip.user_id == user_id
        if trip is not None and not authorized:
            collaborator_result = await db.execute(
                select(TripCollaborator).where(
                    TripCollaborator.trip_id == trip_id,
                    TripCollaborator.user_id == user_id,
                    TripCollaborator.is_active == True,
                )
            )
            authorized = collaborator_result.scalar_one_or_none() is not None

    if not authorized:
        await websocket.send_json({"type": "error", "error": "Not authorized for this trip"})
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    online = await collaboration_manager.connect(trip_id, websocket)
    await websocket.send_json({"type": "connected", "online": online})
    await collaboration_manager.broadcast(
        trip_id,
        {"type": "presence.updated", "online": online},
    )

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        online = await collaboration_manager.disconnect(trip_id, websocket)
        await collaboration_manager.broadcast(
            trip_id,
            {"type": "presence.updated", "online": online},
        )


@router.websocket("/trips/generate-stream")
async def generate_trip_stream(
    websocket: WebSocket,
    token: str = Query(...),
):
    """WebSocket endpoint for streaming trip generation.
    
    Query params:
        - token: JWT authentication token
        
    Expected JSON message from client:
    {
        "destination": "Paris",
        "start_date": "2024-08-01",
        "end_date": "2024-08-05",
        "budget": 3000,
        "interests": ["culture", "food", "art"],
        "travelers": 2
    }
    
    Yields JSON messages:
    {
        "type": "day",
        "day_number": 1,
        "day": { day object }
    }
    or
    {
        "type": "complete",
        "summary": "Generated 5 days",
        "tokens_used": 1234,
        "input_tokens": 456,
        "output_tokens": 789
    }
    or
    {
        "type": "error",
        "error": "Error message"
    }
    """
    await websocket.accept()
    generating_trip_id: int | None = None
    
    try:
        # Authenticate
        try:
            user_id = await get_authenticated_user_id(token)
        except ValueError as e:
            await websocket.send_json({
                "type": "error",
                "error": f"Authentication failed: {str(e)}",
            })
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        
        logger.info(f"WebSocket connected: user_id={user_id}")
        
        # Wait for trip generation request
        try:
            data = await websocket.receive_json()
        except Exception:
            await websocket.send_json({
                "type": "error",
                "error": "Expected a JSON request payload",
            })
            await websocket.close(code=status.WS_1003_UNSUPPORTED_DATA)
            return

        logger.info(f"Received generation request: {data}")
        
        # Parse request
        try:
            destination = data["destination"]
            start_date = date.fromisoformat(data["start_date"])
            end_date = date.fromisoformat(data["end_date"])
            budget = int(data["budget"])
            interests = data.get("interests", [])
            travelers = int(data.get("travelers", 1))
        except (KeyError, ValueError) as e:
            await websocket.send_json({
                "type": "error",
                "error": f"Invalid request data: {str(e)}",
            })
            await websocket.close(code=status.WS_1003_UNSUPPORTED_DATA)
            return
        
        # Get DB session for this user
        async with AsyncSessionLocal() as db:
            # Fetch user preferences
            preferences = await _get_user_preferences(db, user_id)
            
            # Get active prompt version
            prompt_version_result = await db.execute(
                select(PromptVersion).where(PromptVersion.is_active == True).order_by(PromptVersion.created_at.desc())
            )
            active_prompt_version = prompt_version_result.scalars().first()
            
            # Create trip record upfront (status: generating)
            trip = Trip(
                user_id=user_id,
                destination=destination,
                start_date=start_date,
                end_date=end_date,
                budget=budget,
                interests=interests,
                travelers=travelers,
                status=TripStatus.generating,
            )
            db.add(trip)
            await db.flush()
            trip_id = trip.id
            generating_trip_id = trip_id
            # Release SQLite's write lock before waiting on the external AI provider.
            await db.commit()
            
            # Stream generation
            streaming_service = StreamingItineraryService()
            all_days = []
            total_tokens_used = None
            input_tokens = None
            output_tokens = None
            used_fallback = False
            
            async for message in streaming_service.stream_itinerary_generation(
                destination=destination,
                start_date=start_date,
                end_date=end_date,
                budget=budget,
                interests=interests,
                travelers=travelers,
                preferences=preferences,
            ):
                # Stream days immediately; defer the completion message until the trip is saved.
                if message["type"] == "day":
                    all_days.append(message["day"])
                    await websocket.send_json(message)
                elif message["type"] == "complete":
                    total_tokens_used = message.get("tokens_used")
                    input_tokens = message.get("input_tokens")
                    output_tokens = message.get("output_tokens")
                    used_fallback = message.get("fallback", False)
                elif message["type"] == "error":
                    await websocket.send_json(message)
                    # Mark trip as failed
                    trip.status = TripStatus.failed
                    await db.commit()
                    return
            
            # Save itinerary days
            for day_data in all_days:
                day_location = day_data.get("location") or {}
                day = ItineraryDay(
                    trip_id=trip_id,
                    day_number=day_data["day"],
                    title=day_data["title"],
                    activities=day_data.get("activities", []),
                    estimated_cost=day_data.get("estimated_cost", 0),
                    meal_suggestions=day_data.get("meals", {}),
                    location_lat=day_location.get("lat"),
                    location_lng=day_location.get("lng"),
                    location_name=day_location.get("name"),
                )
                db.add(day)
            
            # Mark trip as completed
            trip.status = TripStatus.completed
            
            # Calculate and log cost
            if total_tokens_used is not None and output_tokens is not None:
                cost_usd = CostCalculationService.calculate_cost(
                    provider=streaming_service.provider,
                    model=streaming_service.model,
                    input_tokens=input_tokens or 0,
                    output_tokens=output_tokens or 0,
                )
            else:
                cost_usd = 0.0
            
            trip_generation = TripGeneration(
                trip_id=trip_id,
                prompt_version_id=active_prompt_version.id if active_prompt_version else None,
                model_used="local-fallback" if used_fallback else streaming_service.model,
                tokens_used=total_tokens_used,
                cost_usd=cost_usd,
            )
            db.add(trip_generation)
            
            await db.commit()
            logger.info(f"Trip {trip_id} generation complete: {len(all_days)} days, ${cost_usd:.4f}")
            await websocket.send_json({
                "type": "complete",
                "summary": f"Generated {len(all_days)} days",
                "tokens_used": total_tokens_used,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "trip_id": trip_id,
            })
        
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: user_id={user_id}")
        if generating_trip_id is not None:
            await _mark_trip_failed_if_generating(generating_trip_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        if generating_trip_id is not None:
            try:
                await _mark_trip_failed_if_generating(generating_trip_id)
            except Exception:
                logger.exception("Could not mark interrupted trip generation as failed")
        try:
            await websocket.send_json({
                "type": "error",
                "error": f"Internal error: {str(e)}",
            })
        except Exception:
            pass
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
