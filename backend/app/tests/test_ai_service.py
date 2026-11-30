from datetime import date

import pytest

from app.services.ai_service import AIService


def test_fallback_itinerary_uses_distinct_activities_and_times():
    itinerary = AIService().build_fallback_itinerary(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 3),
        budget=10000,
        interests=["culture", "food"],
        travelers=2,
    )

    activities = [activity for day in itinerary.days for activity in day.activities]
    titles = [activity.title.casefold() for activity in activities]

    assert len(activities) == 9
    assert len(titles) == len(set(titles))
    assert all(len(day.activities) == 3 for day in itinerary.days)
    assert all(
        [activity.time for activity in day.activities]
        == sorted(activity.time for activity in day.activities)
        for day in itinerary.days
    )
    assert all("focus" not in activity.title.casefold() for activity in activities)


def test_fallback_itinerary_uses_distinct_mapped_places_and_coordinates():
    nearby_places = [
        {"name": "Old Fort", "category": "Historic site", "lat": 28.6, "lon": 77.2},
        {"name": "Local Kitchen", "category": "Restaurant", "lat": 28.61, "lon": 77.21},
        {"name": "City Garden", "category": "Park", "lat": 28.62, "lon": 77.22},
        {"name": "City Museum", "category": "Museum", "lat": 28.63, "lon": 77.23},
        {"name": "Market Cafe", "category": "Cafe", "lat": 28.64, "lon": 77.24},
        {"name": "Public Gallery", "category": "Art gallery", "lat": 28.65, "lon": 77.25},
    ]

    itinerary = AIService().build_fallback_itinerary(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
        budget=10000,
        interests=["culture", "food"],
        travelers=2,
        nearby_places=nearby_places,
    )

    activities = [activity for day in itinerary.days for activity in day.activities]
    names = [activity.location.name for activity in activities if activity.location]

    assert names == [place["name"] for place in nearby_places]
    assert all(activity.location is not None for activity in activities)
    assert len(names) == len(set(names))
    assert activities[0].location.lat == 28.6
    assert activities[0].location.lng == 77.2


def test_ai_itinerary_rejects_repeated_activity_titles():
    service = AIService()
    itinerary = service.build_fallback_itinerary(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=10000,
        interests=["culture"],
        travelers=1,
    )
    duplicate_day = itinerary.days[0].model_copy(update={"day": 2, "title": "Day 2"})
    itinerary_with_duplicate = itinerary.model_copy(
        update={"days": [itinerary.days[0], duplicate_day]}
    )

    with pytest.raises(ValueError, match="Repeated activity title"):
        service._ensure_unique_activity_stops(itinerary_with_duplicate)
