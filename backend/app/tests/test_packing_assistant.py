import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient

from app.schemas.ai import AIItineraryResponse
from app.services.packing_assistant_service import PackingAssistantService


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
                        "location": {"lat": 51.5074, "lng": -0.1278, "name": "City Center"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "activity-1-1",
                        "time": "12:00",
                        "title": "Lunch",
                        "description": "Have lunch at a local cafe.",
                        "type": "food",
                        "cost": 20,
                        "location": {"lat": 51.5074, "lng": -0.1278, "name": "Local Cafe"},
                        "duration": "1.5 hours",
                    },
                ],
                "estimated_cost": 45,
                "meals": {"breakfast": "Hotel breakfast", "lunch": "Cafe lunch", "dinner": "Restaurant"},
                "location": {"lat": 51.5074, "lng": -0.1278, "name": "London"},
            }
        ],
    })


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
@patch("app.api.routes.packing_assistant.PackingAssistantService.generate_packing_list", new_callable=AsyncMock)
async def test_get_smart_packing_list(mock_packing_generate, mock_trip_generate, auth_client: AsyncClient):
    mock_packing_generate.return_value = {
        "items": [
            {"item_name": "Rain jacket", "category": "weather", "reason": "Expected showers."},
            {"item_name": "Passport", "category": "documents", "reason": "Required for international travel."},
        ],
        "recommendations": ["Pack a travel umbrella.", "Bring a reusable water bottle."],
        "weather_summary": "Light rain and cool evenings.",
        "season": "autumn",
        "destination": "London",
        "trip_duration_days": 5,
        "travelers": 1,
        "preferences_summary": "Adventure travel style; packed pace",
    }
    mock_trip_generate.return_value = make_mock_itinerary_response()

    # Generate a trip so there is a valid trip ID
    trip_resp = await auth_client.post("/api/trips/generate", json={
        "destination": "London",
        "start_date": "2026-10-01",
        "end_date": "2026-10-05",
        "budget": 1500,
        "interests": ["culture"],
        "travelers": 1,
    })
    assert trip_resp.status_code == 201
    trip_id = trip_resp.json()["id"]

    resp = await auth_client.get(f"/api/trips/{trip_id}/packing-assistant?weather=light%20rain")
    assert resp.status_code == 200
    body = resp.json()
    assert body["season"] == "autumn"
    assert body["destination"] == "London"
    assert body["trip_duration_days"] == 5
    assert body["travelers"] == 1
    assert body["preferences_summary"] == "Adventure travel style; packed pace"
    assert len(body["items"]) == 2
    assert body["recommendations"][0] == "Pack a travel umbrella."


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
@patch("app.api.routes.packing_assistant.PackingAssistantService.generate_packing_list", new_callable=AsyncMock)
async def test_apply_packing_suggestions(mock_generate, mock_trip_generate, auth_client: AsyncClient):
    mock_generate.return_value = {
        "items": [
            {"item_name": "Rain jacket", "category": "weather", "reason": "Expected showers."},
            {"item_name": "Passport", "category": "documents", "reason": "Required for international travel."},
        ],
        "recommendations": ["Pack a travel umbrella."],
        "weather_summary": "Rainy forecast.",
        "season": "autumn",
    }
    mock_trip_generate.return_value = make_mock_itinerary_response()

    trip_resp = await auth_client.post("/api/trips/generate", json={
        "destination": "London",
        "start_date": "2026-10-01",
        "end_date": "2026-10-05",
        "budget": 1500,
        "interests": ["culture"],
        "travelers": 1,
    })
    assert trip_resp.status_code == 201
    trip_id = trip_resp.json()["id"]

    assistant = await auth_client.get(f"/api/trips/{trip_id}/packing-assistant")
    assert assistant.status_code == 200
    items = assistant.json()["items"]
    generate_resp = await auth_client.post(
        f"/api/trips/{trip_id}/packing-assistant/apply",
        json={"items": items},
    )
    assert generate_resp.status_code == 201
    applied_items = generate_resp.json()
    assert len(applied_items) == 2
    assert applied_items[0]["is_ai_suggested"] is True
    assert applied_items[1]["is_ai_suggested"] is True


def test_packing_service_normalizes_recommendations():
    service = PackingAssistantService()
    normalized = service._normalize_recommendations(["One", 2, "Two", "Three"])
    assert normalized == ["One", "Two", "Three"]
