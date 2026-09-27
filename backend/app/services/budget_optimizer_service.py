"""Budget optimization heuristics for travel trip analysis."""
from __future__ import annotations

from typing import Any

from app.models.trip import ItineraryDay, Trip


class BudgetOptimizerService:
    """Generate a pragmatic budget analysis from itinerary day costs."""

    def analyze_trip_budget(self, trip: Trip, itinerary_days: list[ItineraryDay] | None = None) -> dict[str, Any]:
        """Return a structured budget summary and optimization suggestions."""
        days = [day for day in (itinerary_days or []) if day is not None]
        budget_limit = self._normalize_budget(getattr(trip, "budget", None))
        projected_total = self._sum_projected_cost(days)

        if budget_limit <= 0:
            return self._build_unset_budget_response(trip.id)

        if not days:
            projected_total = max(0, min(budget_limit, budget_limit // max(1, 3)))

        remaining_budget = max(0, budget_limit - projected_total)
        savings_potential = max(0, projected_total - budget_limit)
        budget_score = self._calculate_budget_score(projected_total, budget_limit)
        budget_status = self._get_budget_status(projected_total, budget_limit)

        daily_prediction = [
            {
                "day_number": day.day_number,
                "predicted_cost": max(self._normalize_cost(getattr(day, "estimated_cost", 0)), 0),
                "status": self._get_day_status(self._normalize_cost(getattr(day, "estimated_cost", 0)), budget_limit, len(days) or 1),
            }
            for day in days
        ] or [
            {
                "day_number": 1,
                "predicted_cost": max(0, min(budget_limit // max(1, 3), budget_limit)),
                "status": "Balanced",
            }
        ]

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

        summary = (
            f"The projected itinerary spend is ₹{projected_total} against a ₹{budget_limit} budget. "
            f"{budget_status.lower()} with a {budget_score}/100 budget score."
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

    def _build_unset_budget_response(self, trip_id: int) -> dict[str, Any]:
        """Return a safe fallback response when the trip budget is missing or zero."""
        return {
            "trip_id": trip_id,
            "budget_limit": 0,
            "projected_total_cost": 0,
            "estimated_remaining_budget": 0,
            "budget_score": 0,
            "budget_status": "Budget Not Set",
            "savings_potential": 0,
            "daily_spending_prediction": [
                {
                    "day_number": 1,
                    "predicted_cost": 0,
                    "status": "Balanced",
                }
            ],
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
            "summary": "Set a realistic budget to unlock detailed AI budget recommendations.",
        }

    def _sum_projected_cost(self, days: list[ItineraryDay]) -> int:
        """Sum projected day costs while ignoring invalid values."""
        return sum(self._normalize_cost(getattr(day, "estimated_cost", 0)) for day in days)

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
