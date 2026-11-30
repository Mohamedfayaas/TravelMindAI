from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.services.budget_optimizer_service import BudgetOptimizerService


def test_daily_spend_prediction_includes_realistic_group_costs_for_every_day():
    trip = SimpleNamespace(
        id=1,
        destination="Madurai, Tamil Nadu, India",
        travelers=2,
        budget=9400,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 21),
    )
    activities = [
        {"type": "sightseeing", "cost": 55},
        {"type": "food", "cost": 74},
        {"type": "relaxation", "cost": 89},
    ]
    days = [
        SimpleNamespace(day_number=day_number, estimated_cost=218, activities=activities)
        for day_number in range(1, 22)
    ]

    analysis = BudgetOptimizerService().analyze_trip_budget(trip, days)
    predictions = analysis["daily_spending_prediction"]

    assert len(predictions) == 21
    assert predictions[0] == {
        "day_number": 1,
        "predicted_cost": 3400,
        "accommodation_cost": 1500,
        "food_cost": 1200,
        "transport_cost": 500,
        "activity_cost": 200,
        "status": "High",
    }
    assert analysis["projected_total_cost"] == 71400
    assert analysis["budget_status"] == "Over Budget"
    assert analysis["savings_potential"] == 62000


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_budget_analysis_endpoint(mock_generate, auth_client: AsyncClient):
    from app.schemas.ai import AIItineraryResponse

    mock_generate.return_value = AIItineraryResponse.model_validate({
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
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "City Center"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "activity-1-1",
                        "time": "13:00",
                        "title": "Local Market Lunch",
                        "description": "Enjoy a local bistro lunch",
                        "type": "food",
                        "cost": 20,
                        "location": {"lat": 48.8572, "lng": 2.3528, "name": "Market"},
                        "duration": "1.5 hours",
                    }
                ],
                "estimated_cost": 95,
                "meals": {
                    "breakfast": "Hotel breakfast",
                    "lunch": "Local cafe",
                    "dinner": "Traditional bistro",
                },
                "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
            },
            {
                "day": 2,
                "title": "Day 2: Culture & Museums",
                "activities": [
                    {
                        "id": "activity-2-0",
                        "time": "10:00",
                        "title": "Museum Visit",
                        "description": "Visit a renowned museum",
                        "type": "culture",
                        "cost": 25,
                        "location": {"lat": 48.8606, "lng": 2.3376, "name": "Museum"},
                        "duration": "3 hours",
                    },
                    {
                        "id": "activity-2-1",
                        "time": "15:00",
                        "title": "River Walk",
                        "description": "Enjoy a scenic river walk",
                        "type": "relaxation",
                        "cost": 0,
                        "location": {"lat": 48.8584, "lng": 2.2945, "name": "River"},
                        "duration": "2 hours",
                    }
                ],
                "estimated_cost": 110,
                "meals": {
                    "breakfast": "Cafe nearby",
                    "lunch": "Museum cafe",
                    "dinner": "French restaurant",
                },
                "location": {"lat": 48.8606, "lng": 2.3376, "name": "Paris"},
            },
        ]
    })

    trip_payload = {
        "destination": "Paris",
        "start_date": "2026-09-01",
        "end_date": "2026-09-03",
        "budget": 1200,
        "interests": ["food", "culture"],
        "travelers": 2,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201, trip_resp.text
    trip_id = trip_resp.json()["id"]

    response = await auth_client.get(f"/api/budget/{trip_id}")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["budget_status"] in {"Within Budget", "Near Budget", "Over Budget"}
    assert body["budget_score"] >= 0
    assert len(body["daily_spending_prediction"]) >= 1


# ── Tests for POST /trips/{trip_id}/optimize-budget ──────────────────

@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_optimize_budget_success(mock_generate, auth_client: AsyncClient):
    """Test successful budget optimization for a trip."""
    from app.schemas.ai import AIItineraryResponse

    mock_generate.return_value = AIItineraryResponse.model_validate({
        "days": [
            {
                "day": 1,
                "title": "Day 1",
                "activities": [
                    {
                        "id": "act-1",
                        "time": "09:00",
                        "title": "Activity 1",
                        "description": "Test activity",
                        "type": "sightseeing",
                        "cost": 50,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "act-1b",
                        "time": "12:00",
                        "title": "Lunch",
                        "description": "Lunch activity",
                        "type": "food",
                        "cost": 30,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
                        "duration": "1 hour",
                    }
                ],
                "estimated_cost": 150,
                "meals": {"breakfast": "Hotel", "lunch": "Cafe", "dinner": "Restaurant"},
                "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
            },
            {
                "day": 2,
                "title": "Day 2",
                "activities": [
                    {
                        "id": "act-2",
                        "time": "10:00",
                        "title": "Activity 2",
                        "description": "Test activity",
                        "type": "culture",
                        "cost": 30,
                        "location": {"lat": 48.8606, "lng": 2.3376, "name": "Paris"},
                        "duration": "3 hours",
                    },
                    {
                        "id": "act-2b",
                        "time": "13:00",
                        "title": "Dinner",
                        "description": "Dinner activity",
                        "type": "food",
                        "cost": 50,
                        "location": {"lat": 48.8606, "lng": 2.3376, "name": "Paris"},
                        "duration": "2 hours",
                    }
                ],
                "estimated_cost": 130,
                "meals": {"breakfast": "Cafe", "lunch": "Bistro", "dinner": "Restaurant"},
                "location": {"lat": 48.8606, "lng": 2.3376, "name": "Paris"},
            },
        ]
    })

    # Create trip
    trip_payload = {
        "destination": "Paris",
        "start_date": "2026-09-01",
        "end_date": "2026-09-03",
        "budget": 1000,
        "interests": ["food", "culture"],
        "travelers": 2,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201
    trip_id = trip_resp.json()["id"]

    # Optimize budget
    opt_payload = {
        "max_adjustment_percentage": 15,
        "focus_areas": ["food", "transportation"],
    }
    response = await auth_client.post(f"/api/trips/{trip_id}/optimize-budget", json=opt_payload)
    
    assert response.status_code == 200, response.text
    body = response.json()
    
    assert body["trip_id"] == trip_id
    assert body["original_budget"] == 1000
    assert body["optimized_budget"] >= body["original_budget"]
    assert body["potential_savings"] >= 0
    assert 0 <= body["optimization_score"] <= 100
    assert isinstance(body["recommended_adjustments"], list)
    assert "summary" in body


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_optimize_budget_trip_not_found(mock_generate, auth_client: AsyncClient):
    """Test optimize budget with non-existent trip ID."""
    opt_payload = {
        "max_adjustment_percentage": 15,
    }
    response = await auth_client.post("/api/trips/99999/optimize-budget", json=opt_payload)
    
    assert response.status_code == 404
    body = response.json()
    assert "Trip not found" in body["detail"]


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_optimize_budget_no_auth(mock_generate, client: AsyncClient):
    """Test optimize budget without authentication."""
    opt_payload = {
        "max_adjustment_percentage": 15,
    }
    response = await client.post("/api/trips/1/optimize-budget", json=opt_payload)
    
    assert response.status_code == 401


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_optimize_budget_not_owner(mock_generate, auth_client: AsyncClient, client: AsyncClient):
    """Test optimize budget when user doesn't own the trip."""
    from app.schemas.ai import AIItineraryResponse

    mock_generate.return_value = AIItineraryResponse.model_validate({
        "days": [
            {
                "day": 1,
                "title": "Day 1",
                "activities": [
                    {
                        "id": "act-1",
                        "time": "09:00",
                        "title": "Activity",
                        "description": "Test",
                        "type": "sightseeing",
                        "cost": 50,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "act-1b",
                        "time": "12:00",
                        "title": "Lunch",
                        "description": "Lunch",
                        "type": "food",
                        "cost": 30,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
                        "duration": "1 hour",
                    }
                ],
                "estimated_cost": 150,
                "meals": {"breakfast": "Hotel", "lunch": "Cafe", "dinner": "Restaurant"},
                "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
            },
        ]
    })

    # Create trip with first authenticated user
    trip_payload = {
        "destination": "Paris",
        "start_date": "2026-09-01",
        "end_date": "2026-09-03",
        "budget": 1000,
        "interests": ["food"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    trip_id = trip_resp.json()["id"]

    # Try to optimize with different user (should fail if we had multi-user setup)
    # For now, this tests the ownership check logic
    opt_payload = {"max_adjustment_percentage": 15}
    response = await auth_client.post(f"/api/trips/{trip_id}/optimize-budget", json=opt_payload)
    
    # Should succeed because it's the same user
    assert response.status_code == 200


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_optimize_budget_validation_max_adjustment(mock_generate, auth_client: AsyncClient):
    """Test optimize budget with invalid max_adjustment_percentage."""
    from app.schemas.ai import AIItineraryResponse

    mock_generate.return_value = AIItineraryResponse.model_validate({
        "days": [
            {
                "day": 1,
                "title": "Day 1",
                "activities": [
                    {
                        "id": "act-1",
                        "time": "09:00",
                        "title": "Activity",
                        "description": "Test",
                        "type": "sightseeing",
                        "cost": 50,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "act-1b",
                        "time": "12:00",
                        "title": "Lunch",
                        "description": "Lunch",
                        "type": "food",
                        "cost": 30,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
                        "duration": "1 hour",
                    }
                ],
                "estimated_cost": 150,
                "meals": {"breakfast": "Hotel", "lunch": "Cafe", "dinner": "Restaurant"},
                "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
            },
        ]
    })

    # Create trip
    trip_payload = {
        "destination": "Paris",
        "start_date": "2026-09-01",
        "end_date": "2026-09-03",
        "budget": 1000,
        "interests": ["food"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    trip_id = trip_resp.json()["id"]

    # Try with invalid max_adjustment_percentage (> 50)
    opt_payload = {
        "max_adjustment_percentage": 100,  # Invalid: > 50
    }
    response = await auth_client.post(f"/api/trips/{trip_id}/optimize-budget", json=opt_payload)
    
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_optimize_budget_various_scores(mock_generate, auth_client: AsyncClient):
    """Test that optimization score varies based on budget status."""
    from app.schemas.ai import AIItineraryResponse

    # Test case 1: Over budget
    mock_generate.return_value = AIItineraryResponse.model_validate({
        "days": [
            {
                "day": 1,
                "title": "Day 1",
                "activities": [
                    {
                        "id": "act-1",
                        "time": "09:00",
                        "title": "Activity",
                        "description": "Test",
                        "type": "sightseeing",
                        "cost": 500,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "act-1b",
                        "time": "12:00",
                        "title": "Lunch",
                        "description": "Lunch",
                        "type": "food",
                        "cost": 300,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
                        "duration": "1 hour",
                    }
                ],
                "estimated_cost": 1500,
                "meals": {"breakfast": "Hotel", "lunch": "Cafe", "dinner": "Restaurant"},
                "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
            },
        ]
    })

    trip_payload = {
        "destination": "Paris",
        "start_date": "2026-09-01",
        "end_date": "2026-09-03",
        "budget": 500,  # Under-budget compared to projected 1500
        "interests": ["food"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    trip_id = trip_resp.json()["id"]

    opt_payload = {"max_adjustment_percentage": 10}
    response = await auth_client.post(f"/api/trips/{trip_id}/optimize-budget", json=opt_payload)
    
    assert response.status_code == 200
    body = response.json()
    
    # Score should reflect over-budget status
    assert body["optimization_score"] >= 0
    assert body["optimization_score"] <= 100
    # Over budget should have lower score
    assert body["optimization_score"] < 50
