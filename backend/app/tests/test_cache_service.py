from app.services.cache_service import CacheService


def test_itinerary_cache_key_changes_with_preferences():
    common = ("Sample City", "2026-12-01", "2026-12-02", 10000, ["culture"], 2)

    budget_key = CacheService._trip_cache_key(
        *common,
        preferences={"travel_style": "budget", "experience_preferences": ["history"]},
    )
    luxury_key = CacheService._trip_cache_key(
        *common,
        preferences={"travel_style": "luxury", "experience_preferences": ["history"]},
    )
    reordered_key = CacheService._trip_cache_key(
        *common,
        preferences={"experience_preferences": ["history"], "travel_style": "budget"},
    )

    assert budget_key != luxury_key
    assert budget_key == reordered_key
