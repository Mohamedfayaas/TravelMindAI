"""Tests for trip endpoints."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.tests.conftest import signup_verified


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth_client(client):
    """Authenticated client with a test user."""
    token = await signup_verified(client, "triptest@example.com", "testpass123")
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture
def mock_ai_response():
    """Mock AI itinerary response."""
    return {
        "days": [
            {
                "day": 1,
                "title": "Day 1: Arrival & Exploration",
                "activities": [
                    {
                        "id": "activity-1-0",
                        "time": "09:00",
                        "title": "City Center Walk",
                        "description": "Explore the historic city center",
                        "type": "sightseeing",
                        "cost": 0,
                        "location": {"lat": 40.7128, "lng": -74.006, "name": "City Center"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "activity-1-1",
                        "time": "12:00",
                        "title": "Local Market Lunch",
                        "description": "Enjoy street food at the central market",
                        "type": "food",
                        "cost": 15,
                        "location": {"lat": 40.713, "lng": -74.005, "name": "Central Market"},
                        "duration": "1.5 hours",
                    },
                    {
                        "id": "activity-1-2",
                        "time": "20:00",
                        "title": "Nightlife Walk",
                        "description": "Explore the lively bar district after sunset",
                        "type": "nightlife",
                        "cost": 20,
                        "location": {"lat": 40.714, "lng": -74.004, "name": "Riverside Bar District"},
                        "duration": "2 hours",
                    },
                ],
                "estimated_cost": 35,
                "meals": {
                    "breakfast": "Hotel breakfast",
                    "lunch": "Central Market",
                    "dinner": "Rooftop Restaurant",
                },
                "location": {"lat": 40.7128, "lng": -74.006, "name": "New York"},
            },
            {
                "day": 2,
                "title": "Day 2: Culture & Museums",
                "activities": [
                    {
                        "id": "activity-2-0",
                        "time": "10:00",
                        "title": "Art Museum",
                        "description": "Visit the world-renowned art museum",
                        "type": "culture",
                        "cost": 25,
                        "location": {"lat": 40.714, "lng": -74.008, "name": "Art Museum"},
                        "duration": "3 hours",
                    },
                    {
                        "id": "activity-2-1",
                        "time": "14:00",
                        "title": "Historic District Walk",
                        "description": "Stroll through the charming historic district",
                        "type": "sightseeing",
                        "cost": 0,
                        "location": {"lat": 40.715, "lng": -74.009, "name": "Historic District"},
                        "duration": "2 hours",
                    },
                ],
                "estimated_cost": 50,
                "meals": {
                    "breakfast": "Cafe nearby",
                    "lunch": "Museum cafe",
                    "dinner": "Italian Bistro",
                },
                "location": {"lat": 40.714, "lng": -74.008, "name": "New York"},
            },
        ]
    }


# ── Generate ────────────────────────────────────────────────────────

@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_generate_trip_success(mock_generate, auth_client, mock_ai_response):
    from app.schemas.ai import AIItineraryResponse
    mock_generate.return_value = AIItineraryResponse.model_validate(mock_ai_response)

    resp = await auth_client.post("/api/trips/generate", json={
        "destination": "New York",
        "start_date": "2024-08-01",
        "end_date": "2024-08-02",
        "budget": 1000,
        "interests": ["sightseeing", "food", "culture"],
        "travelers": 2,
    })

    assert resp.status_code == 201
    data = resp.json()
    assert data["destination"] == "New York"
    assert len(data["itinerary_days"]) == 2
    assert data["itinerary_days"][0]["title"] == "Day 1: Arrival & Exploration"


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_generate_trip_passes_saved_preferences_to_itinerary(mock_generate, auth_client, mock_ai_response):
    from app.schemas.ai import AIItineraryResponse
    mock_generate.return_value = AIItineraryResponse.model_validate(mock_ai_response)
    preferences = {
        "travel_style": "relaxed",
        "preferred_pace": "relaxed",
        "dietary_restrictions": ["vegetarian"],
        "experience_preferences": ["nature", "local_food"],
        "accessibility_needs": ["low_walking"],
        "preferred_transport": "public_transit",
        "sustainability_priority": True,
    }

    saved = await auth_client.put("/api/user/preferences", json=preferences)
    assert saved.status_code == 200

    response = await auth_client.post("/api/trips/generate", json={
        "destination": "Preference Test City",
        "start_date": "2024-08-01",
        "end_date": "2024-08-02",
        "budget": 1000,
        "interests": ["sightseeing"],
        "travelers": 2,
    })

    assert response.status_code == 201
    assert mock_generate.await_args.kwargs["preferences"] == preferences


@pytest.mark.asyncio
async def test_generate_trip_invalid_dates(auth_client):
    resp = await auth_client.post("/api/trips/generate", json={
        "destination": "Paris",
        "start_date": "2024-08-10",
        "end_date": "2024-08-01",  # End before start
        "budget": 1000,
        "interests": ["food"],
        "travelers": 1,
    })
    assert resp.status_code == 422


def test_trip_create_accepts_a_single_day_trip():
    from app.schemas.trip import TripCreate

    trip = TripCreate(
        destination="Paris",
        start_date="2026-12-10",
        end_date="2026-12-10",
        budget=1000,
        interests=["culture"],
        travelers=1,
    )

    assert trip.start_date == trip.end_date


@pytest.mark.asyncio
async def test_generate_trip_no_auth(client):
    resp = await client.post("/api/trips/generate", json={
        "destination": "Paris",
        "start_date": "2024-08-01",
        "end_date": "2024-08-05",
        "budget": 1000,
        "interests": ["food"],
        "travelers": 1,
    })
    assert resp.status_code == 401


# ── List ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_list_trips(mock_generate, auth_client, mock_ai_response):
    from app.schemas.ai import AIItineraryResponse
    mock_generate.return_value = AIItineraryResponse.model_validate(mock_ai_response)

    # Generate a trip first
    await auth_client.post("/api/trips/generate", json={
        "destination": "Tokyo",
        "start_date": "2024-09-01",
        "end_date": "2024-09-02",
        "budget": 2000,
        "interests": ["food", "culture"],
        "travelers": 1,
    })

    # List trips
    resp = await auth_client.get("/api/trips")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


# ── Detail ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_get_trip_detail(mock_generate, auth_client, mock_ai_response):
    from app.schemas.ai import AIItineraryResponse
    mock_generate.return_value = AIItineraryResponse.model_validate(mock_ai_response)

    # Generate
    resp = await auth_client.post("/api/trips/generate", json={
        "destination": "London",
        "start_date": "2024-10-01",
        "end_date": "2024-10-02",
        "budget": 1500,
        "interests": ["sightseeing"],
        "travelers": 1,
    })
    trip_id = resp.json()["id"]

    # Get detail
    resp = await auth_client.get(f"/api/trips/{trip_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["destination"] == "London"
    assert len(data["itinerary_days"]) == 2


@pytest.mark.asyncio
async def test_get_trip_not_found(auth_client):
    resp = await auth_client.get("/api/trips/99999")
    assert resp.status_code == 404


# ── Delete ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_delete_trip(mock_generate, auth_client, mock_ai_response):
    from app.schemas.ai import AIItineraryResponse
    mock_generate.return_value = AIItineraryResponse.model_validate(mock_ai_response)

    # Generate
    resp = await auth_client.post("/api/trips/generate", json={
        "destination": "DeleteMe",
        "start_date": "2024-11-01",
        "end_date": "2024-11-02",
        "budget": 500,
        "interests": ["relaxation"],
        "travelers": 1,
    })
    trip_id = resp.json()["id"]

    # Delete
    resp = await auth_client.delete(f"/api/trips/{trip_id}")
    assert resp.status_code == 204

    # Verify deleted
    resp = await auth_client.get(f"/api/trips/{trip_id}")
    assert resp.status_code == 404


# ── Ownership ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_trip_ownership(client):
    """Test that users cannot access other users' trips."""
    # Create user A
    token_a = await signup_verified(client, "usera@example.com", "pass12345")

    # Create user B
    token_b = await signup_verified(client, "userb@example.com", "pass12345")

    # Mock and generate trip for user A
    with patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock) as mock_gen:
        from app.schemas.ai import AIItineraryResponse
        mock_gen.return_value = AIItineraryResponse.model_validate({
            "days": [{
                "day": 1, "title": "Test", "activities": [
                    {"id": "a-1-0", "time": "09:00", "title": "Activity 1", "description": "Desc", "type": "sightseeing", "cost": 0, "location": {"lat": 0, "lng": 0, "name": "X"}, "duration": "1h"},
                    {"id": "a-1-1", "time": "11:00", "title": "Activity 2", "description": "Desc", "type": "food", "cost": 0, "location": {"lat": 0, "lng": 0, "name": "X"}, "duration": "1h"},
                ],
                "estimated_cost": 0, "meals": {}, "location": {"lat": 0, "lng": 0, "name": "X"},
            }]
        })

        client.headers["Authorization"] = f"Bearer {token_a}"
        resp = await client.post("/api/trips/generate", json={
            "destination": "Secret",
            "start_date": "2024-12-01",
            "end_date": "2024-12-02",
            "budget": 500,
            "interests": ["food"],
            "travelers": 1,
        })
        assert resp.status_code == 201, f"Trip gen failed: {resp.text}"
        trip_id = resp.json()["id"]

    # User B tries to access user A's trip
    client.headers["Authorization"] = f"Bearer {token_b}"
    resp = await client.get(f"/api/trips/{trip_id}")
    assert resp.status_code == 403

    # User B tries to delete user A's trip
    resp = await client.delete(f"/api/trips/{trip_id}")
    assert resp.status_code == 403
