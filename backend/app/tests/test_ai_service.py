import asyncio
from datetime import date

import pytest

from app.core.config import settings
from app.schemas.ai import AIActivityLocation
from app.services.ai_service import AIService


def test_missing_ai_key_generates_offline_fallback_itinerary(monkeypatch):
    service = AIService()
    monkeypatch.setattr(settings, "OPENAI_API_KEY", None)
    monkeypatch.setattr(service, "provider", "openai")

    async def no_nearby_places(_destination):
        return []

    monkeypatch.setattr(service, "_fetch_nearby_places", no_nearby_places)
    itinerary, usage = asyncio.run(
        service.generate_itinerary(
            destination="Colombo, Sri Lanka",
            start_date=date(2026, 12, 7),
            end_date=date(2026, 12, 9),
            budget=100000,
            interests=["Relaxation", "Nature"],
            travelers=2,
        )
    )

    assert len(itinerary.days) == 3
    assert all(day.activities for day in itinerary.days)
    assert usage.total_tokens == 0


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


def test_fallback_itinerary_respects_accessibility_and_dietary_preferences():
    itinerary = AIService().build_fallback_itinerary(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=10000,
        interests=[],
        travelers=1,
        preferences={
            "experience_preferences": ["local_food"],
            "accessibility_needs": ["low_walking", "step_free"],
            "dietary_restrictions": ["vegetarian"],
            "preferred_transport": "public_transit",
            "sustainability_priority": True,
        },
    )

    day = itinerary.days[0]
    assert len(day.activities) == 2
    assert all("Keep the walk short" in activity.description for activity in day.activities)
    assert all("Confirm step-free" in activity.description for activity in day.activities)
    assert all("public transit" in activity.description for activity in day.activities)
    assert "vegetarian" in day.meals.lunch


def test_fallback_itinerary_uses_distinct_mapped_places_and_coordinates():
    nearby_places = [
        {"name": "Old Fort", "category": "Historic site", "lat": 28.6, "lon": 77.2},
        {"name": "Local Kitchen", "category": "Restaurant", "lat": 28.61, "lon": 77.21},
        {"name": "City Garden", "category": "Park", "lat": 28.62, "lon": 77.22},
        {"name": "City Museum", "category": "Museum", "lat": 28.63, "lon": 77.23},
        {"name": "Market Cafe", "category": "Cafe", "lat": 28.64, "lon": 77.24},
        {"name": "Public Gallery", "category": "Art gallery", "lat": 28.65, "lon": 77.25},
        {"name": "River Temple", "category": "Place of worship", "lat": 28.66, "lon": 77.26},
        {"name": "Hill Viewpoint", "category": "Tourist attraction", "lat": 28.67, "lon": 77.27},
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

    assert set(names) == {
        place["name"]
        for place in nearby_places
        if place["category"] not in {"Restaurant", "Cafe"}
    }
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


def test_ai_itinerary_rejects_generic_activity_and_meal_templates():
    service = AIService()
    itinerary = service.build_fallback_itinerary(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
        budget=10000,
        interests=["culture", "food"],
        travelers=1,
    )
    day_one = itinerary.days[0].model_copy(
        update={
            "activities": [
                itinerary.days[0].activities[0].model_copy(
                    update={"title": "Orientation walk"}
                ),
                *itinerary.days[0].activities[1:],
            ]
        }
    )
    with pytest.raises(ValueError, match="Generic activity title"):
        service._ensure_unique_activity_stops(
            itinerary.model_copy(update={"days": [day_one, itinerary.days[1]]})
        )

    day_one_generic_meal = itinerary.days[0].model_copy(
        update={
            "meals": itinerary.days[0].meals.model_copy(
                update={"breakfast": "Coffee and pastry"}
            )
        }
    )
    with pytest.raises(ValueError, match="Generic breakfast suggestion"):
        service._ensure_unique_activity_stops(
            itinerary.model_copy(
                update={"days": [day_one_generic_meal, itinerary.days[1]]}
            )
        )


def test_ai_generation_prompt_uses_budget_split_and_mapped_local_places():
    service = AIService()
    prompt = service._build_generation_prompt(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
        budget=10000,
        interests=["culture"],
        travelers=2,
        nearby_places=[
            {
                "name": "City Museum",
                "category": "Museum",
                "lat": 9.9,
                "lon": 78.1,
            }
        ],
    )

    assert "25% transport, 30% accommodation, 25% meals" in prompt
    assert "about ₹750" in prompt
    assert "OpenStreetMap" in prompt
    assert "City Museum" in prompt


def test_ai_generation_prompt_applies_experience_accessibility_and_sustainability_preferences():
    prompt = AIService()._build_generation_prompt(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
        budget=10000,
        interests=["culture"],
        travelers=2,
        preferences={
            "experience_preferences": ["local_food", "hidden_gems"],
            "accessibility_needs": ["low_walking", "step_free"],
            "preferred_transport": "public_transit",
            "sustainability_priority": True,
        },
    )

    assert "Experiences to prioritize: local food, hidden gems" in prompt
    assert "Accessibility and comfort needs: low walking, step free" in prompt
    assert "Preferred transport: public transit" in prompt
    assert "Sustainability is a priority" in prompt


def test_ai_generation_prompt_converts_saved_pace_and_style_to_itinerary_guidance():
    prompt = AIService()._build_generation_prompt(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 2),
        budget=10000,
        interests=["culture"],
        travelers=2,
        preferences={
            "travel_style": "budget",
            "preferred_pace": "relaxed",
            "accessibility_needs": ["low_walking"],
        },
    )

    assert "favor free or low-cost attractions" in prompt
    assert "2-3 meaningful activities per day with generous rest time" in prompt
    assert "Accessibility takes priority over a packed pace" in prompt


def test_ai_itinerary_rejects_unmapped_activity_titles_when_live_places_exist():
    service = AIService()
    itinerary = service.build_fallback_itinerary(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=10000,
        interests=["nature"],
        travelers=1,
    )

    with pytest.raises(ValueError, match="does not match an exact nearby mapped place"):
        service._ensure_mapped_activity_stops(
            itinerary,
            [{"name": "City Garden", "lat": 28.6, "lon": 77.2}],
        )


def test_mapped_meal_suggestions_use_distinct_named_venues_and_exact_pins():
    service = AIService()
    places = [
        {
            "name": "Sunrise Cafe",
            "category": "Cafe",
            "cuisine": "South Indian",
            "lat": 8.7,
            "lon": 77.6,
            "map_url": "https://www.openstreetmap.org/node/1",
        },
        {
            "name": "Town Meals Hotel",
            "category": "Restaurant",
            "cuisine": "Tamil",
            "lat": 8.71,
            "lon": 77.61,
            "map_url": "https://www.openstreetmap.org/node/2",
        },
        {
            "name": "Riverbank Restaurant",
            "category": "Restaurant",
            "cuisine": "Vegetarian",
            "lat": 8.72,
            "lon": 77.62,
            "map_url": "https://www.openstreetmap.org/node/3",
        },
    ]
    itinerary = service.build_fallback_itinerary(
        destination="Tirunelveli",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=10000,
        interests=["nature"],
        travelers=1,
    )

    service._attach_mapped_locations(itinerary, places)
    meals = itinerary.days[0].meals
    names = [
        meals.breakfast_location.name,
        meals.lunch_location.name,
        meals.dinner_location.name,
    ]

    assert names == ["Sunrise Cafe", "Town Meals Hotel", "Riverbank Restaurant"]
    assert len(set(names)) == 3
    assert "Sunrise Cafe" in meals.breakfast
    assert meals.lunch_location.lat == 8.71
    assert meals.dinner_location.map_url.endswith("/node/3")


def test_activity_fees_show_group_estimates_from_listed_or_category_data():
    service = AIService()
    places = [
        {
            "name": "Free Temple",
            "category": "Place of worship",
            "lat": 8.7,
            "lon": 77.6,
            "fee": "no",
        },
        {
            "name": "City Museum",
            "category": "Museum",
            "lat": 8.71,
            "lon": 77.61,
            "fee": "yes",
        },
        {
            "name": "Hill Theme Park",
            "category": "Theme park",
            "lat": 8.72,
            "lon": 77.62,
            "charge": "₹500",
        },
    ]
    itinerary = service.build_fallback_itinerary(
        destination="Tirunelveli",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=50000,
        interests=["culture", "adventure"],
        travelers=2,
        nearby_places=places,
    )

    service._attach_mapped_locations(itinerary, places, budget=50000, travelers=2)
    activities = itinerary.days[0].activities

    costs_by_place = {activity.title: activity.cost for activity in activities}
    assert costs_by_place == {
        "Free Temple": 0,
        "City Museum": 300,
        "Hill Theme Park": 1000,
    }
    assert all(activity.cost_is_estimate for activity in activities)
    assert all(activity.cost_note for activity in activities)
    assert itinerary.days[0].estimated_cost == 1300
def test_attach_mapped_locations_replaces_unverified_pins_and_adds_listing_details():
    service = AIService()
    places = [
        {
            "name": "Nellaiappar Temple",
            "category": "Place of worship",
            "address": "East Car Street, Tirunelveli",
            "lat": 8.7285,
            "lon": 77.6890,
            "opening_hours": "Mo-Su 06:00-21:00",
            "fee": "no",
            "map_url": "https://www.openstreetmap.org/way/123",
            "source": "OpenStreetMap",
        }
    ]
    itinerary = service.build_fallback_itinerary(
        destination="Tirunelveli",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=10000,
        interests=["culture"],
        travelers=1,
        nearby_places=places,
    )
    day = itinerary.days[0]
    day.activities[0].location = AIActivityLocation(
        lat=0.0,
        lng=0.0,
        name="Nellaiappar Temple",
    )
    day.activities[1].location = AIActivityLocation(
        lat=12.34,
        lng=56.78,
        name="Invented place",
    )
    day.location = AIActivityLocation(
        lat=12.34,
        lng=56.78,
        name="Invented place",
    )

    service._attach_mapped_locations(itinerary, places)

    verified_location = day.activities[0].location
    assert verified_location is not None
    assert verified_location.lat == 8.7285
    assert verified_location.lng == 77.6890
    assert verified_location.address == "East Car Street, Tirunelveli"
    assert verified_location.opening_hours == "Mo-Su 06:00-21:00"
    assert verified_location.map_url == "https://www.openstreetmap.org/way/123"
    assert day.activities[1].location is None
    assert day.location == verified_location


def test_chennai_itinerary_prioritizes_major_sights_on_day_one():
    service = AIService()
    nearby_places = [
        {"name": "Nearby Cafe", "category": "Cafe", "lat": 13.05, "lon": 80.25},
        {"name": "Marina Beach", "category": "Tourist attraction", "lat": 13.05, "lon": 80.28},
        {"name": "Kapaleeshwarar Temple", "category": "Place of worship", "lat": 13.03, "lon": 80.27},
        {"name": "Fort St George", "category": "Historic site", "lat": 13.08, "lon": 80.28},
    ]

    itinerary = service.build_fallback_itinerary(
        destination="Chennai, Tamil Nadu",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=10000,
        interests=["culture"],
        travelers=2,
        nearby_places=nearby_places,
    )
    prompt = service._build_generation_prompt(
        destination="Chennai, Tamil Nadu",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=10000,
        interests=["culture"],
        travelers=2,
        nearby_places=nearby_places,
    )

    assert itinerary.days[0].activities[0].title == "Kapaleeshwarar Temple"
    assert itinerary.days[0].activities[2].title == "Marina Beach"
    assert "lead with its most important feasible sightseeing highlights on Day 1" in prompt
    assert "Fort St. George" in prompt


def test_ai_itinerary_rejects_activity_fees_over_budget_allocation():
    service = AIService()
    itinerary = service.build_fallback_itinerary(
        destination="Sample City",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 1),
        budget=100,
        interests=["culture"],
        travelers=1,
    )
    day = itinerary.days[0]
    activity = day.activities[0].model_copy(update={"cost": 20})
    over_budget_day = day.model_copy(
        update={
            "activities": [activity, *day.activities[1:]],
            "estimated_cost": 20,
        }
    )

    with pytest.raises(ValueError, match="exceed its suggested budget allocation"):
        service._ensure_budget_fit(
            itinerary.model_copy(update={"days": [over_budget_day]}),
            budget=100,
            expected_days=1,
        )
