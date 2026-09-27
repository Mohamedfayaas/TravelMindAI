"""Integration test for sharing & public copy flow using direct DB inserts."""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_share_and_copy_flow(client: AsyncClient):
    """Create a user, trip, itinerary, and shared link directly via the DB,
    then exercise the public view and copy endpoints.
    """
    # Import DB/session and models
    from app.db.base import AsyncSessionLocal
    from app.models.user import User, UserPreferences
    from app.models.trip import Trip, ItineraryDay
    from app.models.sharing import SharedTrip
    from app.core.security import create_access_token
    from datetime import date

    # Create user + trip directly
    async with AsyncSessionLocal.begin() as session:
        user = User(email="flowtest@example.com", hashed_password="x")
        session.add(user)
        await session.flush()

        trip = Trip(
            user_id=user.id,
            destination="Flowville",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 1),
            budget=100,
            interests=["sightseeing"],
            travelers=1,
            status="completed",
        )
        session.add(trip)
        await session.flush()

        day = ItineraryDay(
            trip_id=trip.id,
            day_number=1,
            title="Day 1",
            activities=[
                {"id": "a1", "time": "09:00", "title": "A", "description": "", "type": "sightseeing", "cost": 0, "location": {"lat": 0, "lng": 0, "name": "X"}, "duration": "1h"},
                {"id": "a2", "time": "12:00", "title": "B", "description": "", "type": "food", "cost": 10, "location": {"lat": 0, "lng": 0, "name": "Y"}, "duration": "1h"},
            ],
            estimated_cost=10,
            meal_suggestions={"breakfast": "None", "lunch": "None", "dinner": "None"},
            location_lat=0.0,
            location_lng=0.0,
            location_name="Flowville Center",
        )
        session.add(day)

        shared = SharedTrip(trip_id=trip.id, share_token=SharedTrip.generate_share_token(), is_public=True)
        session.add(shared)

    # Public GET without auth
    pub = await client.get(f"/api/public/trips/{shared.share_token}")
    assert pub.status_code == 200
    data = pub.json()
    assert data["destination"] == "Flowville"

    # Copy into same user by creating token for the user and POSTing copy
    token = create_access_token(subject=str(user.id))
    client.headers["Authorization"] = f"Bearer {token}"
    resp = await client.post(f"/api/public/trips/{shared.share_token}/copy")
    assert resp.status_code == 200
    result = resp.json()
    assert "new_trip_id" in result
    assert result["new_trip_id"] != trip.id
