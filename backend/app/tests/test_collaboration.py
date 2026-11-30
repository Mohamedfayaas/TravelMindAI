import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch

from app.schemas.ai import AIItineraryResponse


def make_mock_itinerary_response() -> AIItineraryResponse:
    return AIItineraryResponse.model_validate({
        "days": [
            {
                "day": 1,
                "title": "Arrival day",
                "activities": [
                    {
                        "id": "activity-1-0",
                        "time": "09:00",
                        "title": "City walk",
                        "description": "Explore the city.",
                        "type": "sightseeing",
                        "cost": 0,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "City Center"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "activity-1-1",
                        "time": "12:00",
                        "title": "Lunch at local cafe",
                        "description": "Enjoy a local meal.",
                        "type": "food",
                        "cost": 20,
                        "location": {"lat": 48.8566, "lng": 2.3522, "name": "Cafe"},
                        "duration": "1.5 hours",
                    }
                ],
                "estimated_cost": 40,
                "meals": {"breakfast": "Hotel breakfast", "lunch": "Cafe lunch", "dinner": "Restaurant"},
                "location": {"lat": 48.8566, "lng": 2.3522, "name": "Paris"},
            }
        ],
    })


@pytest.mark.asyncio
async def test_collaboration_flow_allows_comment_and_expense(auth_client: AsyncClient) -> None:
    create_trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "Paris, France",
            "start_date": "2025-08-01",
            "end_date": "2025-08-03",
            "budget": 3000,
            "interests": ["culture"],
            "travelers": 1,
        },
    )

    assert create_trip_resp.status_code == 201, create_trip_resp.text
    trip_id = create_trip_resp.json()["id"]

    collaborator_resp = await auth_client.post(
        f"/api/trips/{trip_id}/collaborators",
        json={"email": "other@example.com", "role": "viewer"},
    )
    assert collaborator_resp.status_code == 404, collaborator_resp.text

    comment_resp = await auth_client.post(
        f"/api/trips/{trip_id}/comments",
        json={"message": "Need museum reservations"},
    )
    assert comment_resp.status_code == 201, comment_resp.text
    assert comment_resp.json()["message"] == "Need museum reservations"

    invalid_expense_resp = await auth_client.post(
        f"/api/trips/{trip_id}/expenses",
        json={"description": "Unrelated user", "amount": 30, "split_with": [999999]},
    )
    assert invalid_expense_resp.status_code == 400

    expense_resp = await auth_client.post(
        f"/api/trips/{trip_id}/expenses",
        json={"description": "Metro cards", "amount": 30, "split_with": []},
    )
    assert expense_resp.status_code == 201, expense_resp.text
    assert expense_resp.json()["description"] == "Metro cards"
    assert expense_resp.json()["per_person_share"] == 30
    assert expense_resp.json()["split_with"] == []

    comments_resp = await auth_client.get(f"/api/trips/{trip_id}/comments")
    assert comments_resp.status_code == 200, comments_resp.text
    assert len(comments_resp.json()) == 1

    expenses_resp = await auth_client.get(f"/api/trips/{trip_id}/expenses")
    assert expenses_resp.status_code == 200, expenses_resp.text
    assert len(expenses_resp.json()) == 1


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_activity_suggestion_creation(mock_trip_generate, auth_client: AsyncClient) -> None:
    """Test creating activity suggestions for collaborative planning."""
    mock_trip_generate.return_value = make_mock_itinerary_response()
    
    trip_payload = {
        "destination": "Paris, France",
        "start_date": "2025-08-01",
        "end_date": "2025-08-03",
        "budget": 3000,
        "interests": ["culture"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201
    trip_id = trip_resp.json()["id"]
    
    # Get itinerary to find a day
    trip_detail = await auth_client.get(f"/api/trips/{trip_id}")
    assert trip_detail.status_code == 200
    itinerary_days = trip_detail.json()["itinerary_days"]
    assert len(itinerary_days) > 0
    day_id = itinerary_days[0]["id"]
    
    # Create activity suggestion
    suggestion_payload = {
        "activity_title": "Louvre Museum Visit",
        "description": "Guided tour of the Louvre Museum with focus on Renaissance art",
        "estimated_cost": 45,
        "activity_type": "culture",
        "itinerary_day_id": day_id,
        "reason_for_suggestion": "Alternative to the current sightseeing activity",
    }
    sugg_resp = await auth_client.post(
        f"/api/trips/{trip_id}/activity-suggestions",
        json=suggestion_payload,
    )
    assert sugg_resp.status_code == 201, sugg_resp.text
    sugg_data = sugg_resp.json()
    assert sugg_data["activity_title"] == "Louvre Museum Visit"
    assert sugg_data["vote_count"] == 0
    assert sugg_data["support_votes"] == 0
    suggestion_id = sugg_data["id"]
    
    # Get all suggestions
    suggestions_resp = await auth_client.get(f"/api/trips/{trip_id}/activity-suggestions")
    assert suggestions_resp.status_code == 200, suggestions_resp.text
    suggestions = suggestions_resp.json()
    assert len(suggestions) == 1
    assert suggestions[0]["id"] == suggestion_id


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_activity_suggestion_voting(mock_trip_generate, auth_client: AsyncClient) -> None:
    """Test voting on activity suggestions."""
    mock_trip_generate.return_value = make_mock_itinerary_response()
    
    trip_payload = {
        "destination": "Paris, France",
        "start_date": "2025-08-01",
        "end_date": "2025-08-03",
        "budget": 3000,
        "interests": ["culture"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    trip_id = trip_resp.json()["id"]
    
    trip_detail = await auth_client.get(f"/api/trips/{trip_id}")
    itinerary_days = trip_detail.json()["itinerary_days"]
    day_id = itinerary_days[0]["id"]
    
    # Create suggestion
    suggestion_payload = {
        "activity_title": "Louvre Museum",
        "description": "Visit the Louvre",
        "estimated_cost": 45,
        "activity_type": "culture",
        "itinerary_day_id": day_id,
    }
    sugg_resp = await auth_client.post(
        f"/api/trips/{trip_id}/activity-suggestions",
        json=suggestion_payload,
    )
    suggestion_id = sugg_resp.json()["id"]
    
    # Vote on suggestion (support)
    vote_payload = {"vote_value": 1}
    vote_resp = await auth_client.post(
        f"/api/trips/{trip_id}/activity-suggestions/{suggestion_id}/vote",
        json=vote_payload,
    )
    assert vote_resp.status_code == 201, vote_resp.text
    vote_data = vote_resp.json()
    assert vote_data["vote_value"] == 1
    
    # Get suggestion and verify vote count
    detail_resp = await auth_client.get(
        f"/api/trips/{trip_id}/activity-suggestions/{suggestion_id}"
    )
    assert detail_resp.status_code == 200, detail_resp.text
    detail_data = detail_resp.json()
    assert detail_data["vote_count"] == 1
    assert detail_data["support_votes"] == 1
    assert detail_data["skip_votes"] == 0
    assert detail_data["user_vote"] == 1


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_activity_suggestion_vote_change(mock_trip_generate, auth_client: AsyncClient) -> None:
    """Test changing a vote on an activity suggestion."""
    mock_trip_generate.return_value = make_mock_itinerary_response()
    
    trip_payload = {
        "destination": "Paris, France",
        "start_date": "2025-08-01",
        "end_date": "2025-08-03",
        "budget": 3000,
        "interests": ["culture"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    trip_id = trip_resp.json()["id"]
    
    trip_detail = await auth_client.get(f"/api/trips/{trip_id}")
    itinerary_days = trip_detail.json()["itinerary_days"]
    day_id = itinerary_days[0]["id"]
    
    # Create suggestion
    suggestion_payload = {
        "activity_title": "Arc de Triomphe",
        "description": "Visit Arc de Triomphe",
        "estimated_cost": 15,
        "activity_type": "sightseeing",
        "itinerary_day_id": day_id,
    }
    sugg_resp = await auth_client.post(
        f"/api/trips/{trip_id}/activity-suggestions",
        json=suggestion_payload,
    )
    suggestion_id = sugg_resp.json()["id"]
    
    # Vote support
    vote_resp = await auth_client.post(
        f"/api/trips/{trip_id}/activity-suggestions/{suggestion_id}/vote",
        json={"vote_value": 1},
    )
    assert vote_resp.json()["vote_value"] == 1
    
    # Change vote to skip
    vote_resp = await auth_client.post(
        f"/api/trips/{trip_id}/activity-suggestions/{suggestion_id}/vote",
        json={"vote_value": -1},
    )
    assert vote_resp.status_code == 201
    assert vote_resp.json()["vote_value"] == -1
    
    # Verify vote is updated
    detail_resp = await auth_client.get(
        f"/api/trips/{trip_id}/activity-suggestions/{suggestion_id}"
    )
    detail_data = detail_resp.json()
    assert detail_data["support_votes"] == 0
    assert detail_data["skip_votes"] == 1
    assert detail_data["user_vote"] == -1


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_activity_suggestion_invalid_day(mock_trip_generate, auth_client: AsyncClient) -> None:
    """Test activity suggestion with non-existent itinerary day."""
    mock_trip_generate.return_value = make_mock_itinerary_response()
    
    trip_payload = {
        "destination": "Paris, France",
        "start_date": "2025-08-01",
        "end_date": "2025-08-03",
        "budget": 3000,
        "interests": ["culture"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    trip_id = trip_resp.json()["id"]
    
    # Try to create suggestion with non-existent day
    suggestion_payload = {
        "activity_title": "Museum",
        "description": "Visit museum",
        "estimated_cost": 45,
        "activity_type": "culture",
        "itinerary_day_id": 9999,  # Non-existent day
    }
    sugg_resp = await auth_client.post(
        f"/api/trips/{trip_id}/activity-suggestions",
        json=suggestion_payload,
    )
    assert sugg_resp.status_code == 404


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_activity_suggestion_no_auth(mock_trip_generate, client: AsyncClient) -> None:
    """Test activity suggestions require authentication."""
    sugg_resp = await client.post(
        "/api/trips/1/activity-suggestions",
        json={"activity_title": "Test", "description": "Test", "estimated_cost": 10, "activity_type": "culture", "itinerary_day_id": 1},
    )
    assert sugg_resp.status_code == 401


@pytest.mark.asyncio
async def test_comment_validation_rejects_empty_message(auth_client: AsyncClient) -> None:
    create_trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "Rome, Italy",
            "start_date": "2025-08-01",
            "end_date": "2025-08-03",
            "budget": 2500,
            "interests": ["food"],
            "travelers": 2,
        },
    )
    assert create_trip_resp.status_code == 201, create_trip_resp.text
    trip_id = create_trip_resp.json()["id"]

    comment_resp = await auth_client.post(
        f"/api/trips/{trip_id}/comments",
        json={"message": "   "},
    )
    assert comment_resp.status_code == 422, comment_resp.text
