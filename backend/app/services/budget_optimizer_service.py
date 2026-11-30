"""Budget optimization heuristics for travel trip analysis."""
from __future__ import annotations

from datetime import date
import math
from typing import Any

from app.models.trip import ItineraryDay, Trip


class BudgetOptimizerService:
    """Generate a pragmatic budget analysis from itinerary day costs."""

    def analyze_trip_budget(self, trip: Trip, itinerary_days: list[ItineraryDay] | None = None) -> dict[str, Any]:
        """Return a structured budget summary and optimization suggestions."""
        days = [day for day in (itinerary_days or []) if day is not None]
        budget_limit = self._normalize_budget(getattr(trip, "budget", None))
        day_count = len(days) or self._trip_day_count(trip)
        daily_prediction = self._estimate_daily_spending(
            trip=trip,
            days=days,
            day_count=day_count,
            budget_limit=budget_limit,
        )
        projected_total = sum(day["predicted_cost"] for day in daily_prediction)

        if budget_limit <= 0:
            return self._build_unset_budget_response(
                trip_id=trip.id,
                destination=getattr(trip, "destination", "your destination"),
                travelers=self._normalize_travelers(getattr(trip, "travelers", 1)),
                projected_total=projected_total,
                daily_prediction=daily_prediction,
            )

        remaining_budget = max(0, budget_limit - projected_total)
        savings_potential = max(0, projected_total - budget_limit)
        budget_score = self._calculate_budget_score(projected_total, budget_limit)
        budget_status = self._get_budget_status(projected_total, budget_limit)

        cheaper_alternatives = [
            {
                "title": "Switch to public transport",
                "description": "Use metro, trams, or shared shuttles instead of private transfers to reduce daily transit costs.",
                "estimated_savings": min(120, max(30, budget_limit // 10)),
                "impact": "High",
            },
            {
                "title": "Balance premium meals with local dining",
                "description": "Replace some restaurant meals with local cafés and street food for a more affordable experience.",
                "estimated_savings": min(100, max(25, budget_limit // 12)),
                "impact": "Medium",
            },
            {
                "title": "Prioritize free attractions",
                "description": "Keep the itinerary focused on free city highlights and museum-free days to stretch the budget further.",
                "estimated_savings": min(80, max(20, budget_limit // 15)),
                "impact": "Medium",
            },
        ]

        ai_recommendations = [
            {
                "title": "Rebalance the itinerary",
                "description": "Shift a few high-cost attractions into lower-cost alternatives to preserve the trip experience while staying inside budget.",
                "estimated_savings": max(0, min(200, budget_limit // 8)),
            },
            {
                "title": "Use a weekday-friendly schedule",
                "description": "Schedule premium activities on weekdays where entry fees are often lower and crowd levels are lighter.",
                "estimated_savings": max(0, min(150, budget_limit // 10)),
            },
        ]

        budget_comparison = (
            f"approximately ₹{savings_potential} over budget"
            if savings_potential
            else f"approximately ₹{remaining_budget} under budget"
        )
        summary = (
            f"Estimated group spending for {day_count} day(s) in {getattr(trip, 'destination', 'your destination')} "
            f"is ₹{projected_total} (about ₹{round(projected_total / day_count):,} per day for "
            f"{self._normalize_travelers(getattr(trip, 'travelers', 1))} traveler(s)), against a ₹{budget_limit} budget. "
            f"The estimate includes a basic stay, three meals, local transport, and listed paid activities; "
            f"it is a planning estimate, not a live quote. It is {budget_comparison}."
        )

        return {
            "trip_id": trip.id,
            "budget_limit": budget_limit,
            "projected_total_cost": projected_total,
            "estimated_remaining_budget": remaining_budget,
            "budget_score": budget_score,
            "budget_status": budget_status,
            "savings_potential": savings_potential,
            "daily_spending_prediction": daily_prediction,
            "cheaper_alternatives": cheaper_alternatives,
            "ai_recommendations": ai_recommendations,
            "summary": summary,
        }

    def _build_unset_budget_response(
        self,
        trip_id: int,
        destination: str,
        travelers: int,
        projected_total: int,
        daily_prediction: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Return estimated costs even when the trip budget has not been set."""
        return {
            "trip_id": trip_id,
            "budget_limit": 0,
            "projected_total_cost": projected_total,
            "estimated_remaining_budget": 0,
            "budget_score": 0,
            "budget_status": "Budget Not Set",
            "savings_potential": 0,
            "daily_spending_prediction": daily_prediction,
            "cheaper_alternatives": [
                {
                    "title": "Define a realistic travel budget",
                    "description": "Set your total trip budget first so the planner can suggest precise savings opportunities.",
                    "estimated_savings": 0,
                    "impact": "Low",
                }
            ],
            "ai_recommendations": [
                {
                    "title": "Create a budget baseline",
                    "description": "Add a budget estimate for the trip so the planner can produce more useful recommendations.",
                    "estimated_savings": 0,
                }
            ],
            "summary": (
                f"Estimated group spending for {destination} is about ₹{projected_total:,} for "
                f"{travelers} traveler(s), including a basic stay, three meals, local transport, "
                "and listed paid activities. This is a planning estimate, not a live quote. "
                "Set a budget to compare it with your plan."
            ),
        }

    def _estimate_daily_spending(
        self,
        trip: Trip,
        days: list[ItineraryDay],
        day_count: int,
        budget_limit: int,
    ) -> list[dict[str, Any]]:
        travelers = self._normalize_travelers(getattr(trip, "travelers", 1))
        room_count = math.ceil(travelers / 2)
        destination = str(getattr(trip, "destination", "") or "")
        is_india_trip = self._is_india_destination(destination)

        if is_india_trip:
            room_rate, meal_rate, transport_rate = 1500, 600, 400 + max(0, travelers - 1) * 100
        else:
            room_rate, meal_rate, transport_rate = 7000, 2500, 1200 + max(0, travelers - 1) * 600

        base_accommodation = room_rate * room_count
        base_food = meal_rate * travelers
        base_essentials = base_accommodation + base_food + transport_rate
        daily_budget = budget_limit / max(1, day_count) if budget_limit else 0
        spend_tier = max(1.0, min(3.0, daily_budget / max(1, base_essentials)))
        accommodation_cost = self._round_up_to_hundreds(base_accommodation * spend_tier)
        food_cost = self._round_up_to_hundreds(base_food * spend_tier)
        transport_cost = self._round_up_to_hundreds(transport_rate * spend_tier)

        predictions = []
        prediction_days = days or [None] * day_count
        for index, day in enumerate(prediction_days, start=1):
            activity_cost = self._activity_cost(day)
            predicted_cost = accommodation_cost + food_cost + transport_cost + activity_cost
            day_number = self._normalize_cost(getattr(day, "day_number", index)) if day else index
            predictions.append({
                "day_number": day_number or index,
                "predicted_cost": predicted_cost,
                "accommodation_cost": accommodation_cost,
                "food_cost": food_cost,
                "transport_cost": transport_cost,
                "activity_cost": activity_cost,
                "status": (
                    self._get_day_status(predicted_cost, budget_limit, day_count)
                    if budget_limit > 0 else "Budget Not Set"
                ),
            })
        return predictions

    def _activity_cost(self, day: ItineraryDay | None) -> int:
        if day is None:
            return 0

        activities = getattr(day, "activities", None)
        if isinstance(activities, list) and activities:
            activity_total = sum(
                self._normalize_cost(activity.get("cost", 0))
                for activity in activities
                if isinstance(activity, dict)
                and str(activity.get("type", "")).lower() not in {"food", "transit"}
            )
        else:
            activity_total = self._normalize_cost(getattr(day, "estimated_cost", 0))
        return self._round_up_to_hundreds(activity_total)

    def _normalize_travelers(self, value: Any) -> int:
        try:
            return max(1, int(value))
        except (TypeError, ValueError):
            return 1

    def _is_india_destination(self, destination: str) -> bool:
        india_markers = (
            "india", "tamil nadu", "madurai", "coimbatore", "sivakasi", "chennai",
            "mumbai", "delhi", "bengaluru", "bangalore", "hyderabad", "kolkata",
            "jaipur", "goa", "kochi", "kerala", "ooty", "mysore", "pune",
        )
        normalized = destination.casefold()
        return any(marker in normalized for marker in india_markers)

    def _trip_day_count(self, trip: Trip) -> int:
        start_date = getattr(trip, "start_date", None)
        end_date = getattr(trip, "end_date", None)
        if isinstance(start_date, date) and isinstance(end_date, date):
            return max(1, (end_date - start_date).days + 1)
        return 1

    def _round_up_to_hundreds(self, amount: float) -> int:
        """Round estimated travel costs up to a practical INR amount."""
        return int(math.ceil(amount / 100) * 100) if amount > 0 else 0

    def _normalize_budget(self, value: Any) -> int:
        """Normalize a budget value to a non-negative integer."""
        try:
            normalized = int(value)
        except (TypeError, ValueError):
            return 0
        return max(0, normalized)

    def _normalize_cost(self, value: Any) -> int:
        """Normalize a cost value to a non-negative integer."""
        try:
            normalized = int(value)
        except (TypeError, ValueError):
            return 0
        return max(0, normalized)

    def _calculate_budget_score(self, projected_total: int, budget_limit: int) -> int:
        if budget_limit <= 0:
            return 0
        if projected_total <= budget_limit:
            return max(70, min(100, 100 - int(((budget_limit - projected_total) / budget_limit) * 20)))
        ratio = projected_total / budget_limit
        return max(0, min(100, int(round(100 - ((ratio - 1) * 100)))))

    def _get_budget_status(self, projected_total: int, budget_limit: int) -> str:
        if budget_limit <= 0:
            return "Budget Not Set"
        if projected_total <= budget_limit:
            return "Within Budget"
        if projected_total <= budget_limit * 1.15:
            return "Near Budget"
        return "Over Budget"

    def _get_day_status(self, predicted_cost: int, budget_limit: int, day_count: int) -> str:
        average_budget_per_day = max(1, budget_limit // max(1, day_count))
        if predicted_cost <= average_budget_per_day:
            return "Balanced"
        if predicted_cost <= average_budget_per_day * 1.2:
            return "Moderate"
        return "High"
