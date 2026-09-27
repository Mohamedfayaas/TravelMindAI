import pytest


from app.services.budget_optimizer_service import BudgetOptimizerService
from app.models.trip import Trip, ItineraryDay


def make_trip(budget: int = 1000) -> Trip:
    t = Trip()
    t.id = 1
    t.user_id = 1
    t.destination = "Testville"
    t.start_date = None
    t.end_date = None
    t.budget = budget
    return t


def make_days() -> list[ItineraryDay]:
    d1 = ItineraryDay()
    d1.day_number = 1
    d1.estimated_cost = 300
    d1.title = "Day 1"

    d2 = ItineraryDay()
    d2.day_number = 2
    d2.estimated_cost = 400
    d2.title = "Day 2"

    return [d1, d2]


def test_budget_analysis_within_budget():
    service = BudgetOptimizerService()
    trip = make_trip(1000)
    days = make_days()
    out = service.analyze_trip_budget(trip=trip, itinerary_days=days)
    assert out["trip_id"] == trip.id
    assert out["projected_total_cost"] == 700
    assert out["budget_status"] == "Within Budget"


def test_budget_analysis_over_budget():
    service = BudgetOptimizerService()
    trip = make_trip(500)
    days = make_days()
    out = service.analyze_trip_budget(trip=trip, itinerary_days=days)
    assert out["projected_total_cost"] == 700
    assert out["budget_status"] in ("Near Budget", "Over Budget")


def test_budget_analysis_handles_zero_budget():
    service = BudgetOptimizerService()
    trip = make_trip(0)
    out = service.analyze_trip_budget(trip=trip, itinerary_days=[])
    assert out["budget_limit"] == 0
    assert out["budget_status"] == "Budget Not Set"
    assert out["budget_score"] == 0
    assert out["daily_spending_prediction"]
