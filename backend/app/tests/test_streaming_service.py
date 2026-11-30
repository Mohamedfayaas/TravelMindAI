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


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["openai", "gemini"])
async def test_missing_ai_key_streams_a_labeled_basic_itinerary(monkeypatch, provider):
    monkeypatch.setattr(settings, "AI_PROVIDER", provider)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", None)
    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)
    monkeypatch.setattr(
        "app.services.ai_service.get_nearby_activities",
        AsyncMock(return_value=[]),
    )
    service = StreamingItineraryService()

    messages = [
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

    days = [message for message in messages if message["type"] == "day"]
    completion = messages[-1]
    assert len(days) == 2
    assert completion["type"] == "complete"
    assert completion["fallback"] is True
    assert "nearby mapped places could not be loaded" in completion["fallback_notice"]
    assert all(day["day"]["location"] is None for day in days)
    assert all(
        activity["location"] is None
        for day in days
        for activity in day["day"]["activities"]
    )
    activities = [
        activity["title"]
        for day in days
        for activity in day["day"]["activities"]
    ]
    assert len(activities) == len(set(activities))


@pytest.mark.asyncio
async def test_missing_ai_key_uses_mapped_place_coordinates(monkeypatch):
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
                    "name": "City Cafe",
                    "category": "Cafe",
                    "lat": 9.92,
                    "lon": 78.12,
                    "distance_meters": 200,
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

    messages = [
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

    activities = messages[0]["day"]["activities"]
    assert [activity["title"] for activity in activities] == [
        "Meenakshi Amman Temple",
        "City Cafe",
        "Temple Park",
    ]
    assert activities[0]["location"] == {
        "lat": 9.9195,
        "lng": 78.1193,
        "name": "Meenakshi Amman Temple",
    }
    assert "OpenStreetMap" in messages[-1]["fallback_notice"]
