import asyncio
from datetime import date
from unittest.mock import AsyncMock

import pytest

from app.core.config import settings
from app.services.streaming_service import StreamingItineraryService


def test_openai_client_constructs_with_httpx_028(monkeypatch):
    monkeypatch.setattr(settings, "AI_PROVIDER", "openai")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "local-test-key")

    service = StreamingItineraryService()

    assert service.openai_client is not None


@pytest.mark.parametrize("provider", ["openai", "gemini"])
def test_missing_ai_key_generates_starter_plan_when_map_listings_are_unavailable(monkeypatch, provider):
    monkeypatch.setattr(settings, "AI_PROVIDER", provider)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", None)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)
    monkeypatch.setattr(
        "app.services.ai_service.get_nearby_activities",
        AsyncMock(return_value=[]),
    )
    service = StreamingItineraryService()

    async def collect_messages():
        return [
            message
            async for message in service.stream_itinerary_generation(
                destination="Madurai, Tamil Nadu, India",
                start_date=date(2026, 12, 1),
                end_date=date(2026, 12, 2),
                budget=10000,
                interests=["culture"],
                travelers=2,
            )
        ]

    messages = asyncio.run(collect_messages())

    assert [message["type"] for message in messages] == ["day", "day", "complete"]
    assert all(len(message["day"]["activities"]) == 3 for message in messages[:-1])
    assert messages[-1]["fallback"] is True
    assert "not verified venue listings" in messages[-1]["fallback_notice"]


def test_missing_ai_key_uses_mapped_place_coordinates(monkeypatch):
    monkeypatch.setattr(settings, "AI_PROVIDER", "openai")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", None)
    monkeypatch.setattr(
        "app.services.ai_service.get_nearby_activities",
        AsyncMock(
            return_value=[
                {
                    "name": "Meenakshi Amman Temple",
                    "category": "Place of worship",
                    "lat": 9.9195,
                    "lon": 78.1193,
                    "distance_meters": 100,
                },
                {
                    "name": "City Museum",
                    "category": "Museum",
                    "lat": 9.9205,
                    "lon": 78.1205,
                    "distance_meters": 150,
                },
                {
                    "name": "City Cafe",
                    "category": "Cafe",
                    "lat": 9.92,
                    "lon": 78.12,
                    "distance_meters": 200,
                },
                {
                    "name": "Town Restaurant",
                    "category": "Restaurant",
                    "lat": 9.922,
                    "lon": 78.122,
                    "distance_meters": 250,
                },
                {
                    "name": "Market Restaurant",
                    "category": "Restaurant",
                    "lat": 9.923,
                    "lon": 78.123,
                    "distance_meters": 275,
                },
                {
                    "name": "Temple Park",
                    "category": "Park",
                    "lat": 9.921,
                    "lon": 78.121,
                    "distance_meters": 300,
                },
            ]
        ),
    )
    service = StreamingItineraryService()

    async def collect_messages():
        return [
            message
            async for message in service.stream_itinerary_generation(
                destination="Madurai",
                start_date=date(2026, 12, 1),
                end_date=date(2026, 12, 1),
                budget=10000,
                interests=["culture", "food"],
                travelers=2,
            )
        ]

    messages = asyncio.run(collect_messages())

    activities = messages[0]["day"]["activities"]
    activities_by_name = {
        activity["title"]: activity for activity in activities
    }
    assert set(activities_by_name) == {
        "Meenakshi Amman Temple",
        "Temple Park",
        "City Museum",
    }
    temple = activities_by_name["Meenakshi Amman Temple"]
    assert temple["location"]["lat"] == 9.9195
    assert temple["location"]["lng"] == 78.1193
    assert temple["location"]["name"] == "Meenakshi Amman Temple"
    assert temple["cost_is_estimate"] is True
    assert temple["cost"] == 0
    assert messages[0]["day"]["meals"]["breakfast_location"]["name"] == "City Cafe"
    assert messages[0]["day"]["meals"]["lunch_location"]["name"] == "Town Restaurant"
    assert messages[0]["day"]["meals"]["dinner_location"]["name"] == "Market Restaurant"
    assert "OpenStreetMap" in messages[-1]["fallback_notice"]
