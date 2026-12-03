"""Budget optimization heuristics for travel trip analysis."""
from __future__ import annotations

from datetime import date
import math
from typing import Any

from app.core.currencies import currency_code_for_destination, currency_symbol
from app.models.trip import ItineraryDay, Trip


class BudgetOptimizerService:
    """Generate a pragmatic budget analysis from itinerary day costs."""

    def analyze_trip_budget(self, trip: Trip, itinerary_days: list[ItineraryDay] | None = None) -> dict[str, Any]:
        """Return a structured budget summary and optimization suggestions."""
        days = [day for day in (itinerary_days or []) if day is not None]
        budget_limit = self._normalize_budget(getattr(trip, "budget", None))
        destination = getattr(trip, "destination", "your destination")
        currency_code = getattr(
            trip, "currency_code", currency_code_for_destination(destination)
        )
        symbol = currency_symbol(currency_code)
        day_count = len(days) or self._trip_day_count(trip)
        daily_prediction = self._estimate_daily_spending(
            trip=trip,
            days=days,
            day_count=day_count,
            budget_limit=budget_limit,
            currency_code=currency_code,
        )
        projected_total = sum(day["predicted_cost"] for day in daily_prediction)

        if budget_limit <= 0:
            return self._build_unset_budget_response(
                trip_id=trip.id,
                destination=destination,
                travelers=self._normalize_travelers(getattr(trip, "travelers", 1)),
                projected_total=projected_total,
                daily_prediction=daily_prediction,
                currency_code=currency_code,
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
            f"approximately {symbol}{savings_potential:,} over budget"
            if savings_potential
            else f"approximately {symbol}{remaining_budget:,} under budget"
        )
        summary = (
            f"Estimated group spending for {day_count} day(s) in {getattr(trip, 'destination', 'your destination')} "
            f"is {symbol}{projected_total:,} (about {symbol}{round(projected_total / day_count):,} per day for "
            f"{self._normalize_travelers(getattr(trip, 'travelers', 1))} traveler(s)), against a {symbol}{budget_limit:,} budget. "
            f"The estimate includes a basic stay, three meals, local transport, and listed paid activities; "
            f"it is a planning estimate in {currency_code}, not a live quote. It is {budget_comparison}."
        )

        return {
            "trip_id": trip.id,
            "currency_code": currency_code,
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
        currency_code: str,
    ) -> dict[str, Any]:
        """Return estimated costs even when the trip budget has not been set."""
        symbol = currency_symbol(currency_code)
        return {
            "trip_id": trip_id,
            "currency_code": currency_code,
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
                f"Estimated group spending for {destination} is about {symbol}{projected_total:,} for "
                f"{travelers} traveler(s), including a basic stay, three meals, local transport, "
                f"and listed paid activities. This is a planning estimate in {currency_code}, not a live quote. "
                "Set a budget to compare it with your plan."
            ),
        }

    def _estimate_daily_spending(
        self,
        trip: Trip,
        days: list[ItineraryDay],
        day_count: int,
        budget_limit: int,
        currency_code: str,
    ) -> list[dict[str, Any]]:
        travelers = self._normalize_travelers(getattr(trip, "travelers", 1))
        room_count = math.ceil(travelers / 2)
        room_rate, meal_rate, transport_base, rounding_unit = self._daily_cost_profile(currency_code)
        transport_rate = transport_base + max(0, travelers - 1) * max(1, transport_base // 4)

        base_accommodation = room_rate * room_count
        base_food = meal_rate * travelers
        base_essentials = base_accommodation + base_food + transport_rate
        daily_budget = budget_limit / max(1, day_count) if budget_limit else 0
        spend_tier = max(1.0, min(3.0, daily_budget / max(1, base_essentials)))
        accommodation_cost = self._round_up(base_accommodation * spend_tier, rounding_unit)
        food_cost = self._round_up(base_food * spend_tier, rounding_unit)
        transport_cost = self._round_up(transport_rate * spend_tier, rounding_unit)

        predictions = []
        prediction_days = days or [None] * day_count
        for index, day in enumerate(prediction_days, start=1):
            activity_cost = self._activity_cost(day, rounding_unit)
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

    def _activity_cost(self, day: ItineraryDay | None, rounding_unit: int = 100) -> int:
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
        return self._round_up(activity_total, rounding_unit)

    def _normalize_travelers(self, value: Any) -> int:
        try:
            return max(1, int(value))
        except (TypeError, ValueError):
            return 1

    def _daily_cost_profile(self, currency_code: str) -> tuple[int, int, int, int]:
        profiles = {
            "INR": (1500, 600, 400, 100),
            "USD": (140, 50, 35, 1),
            "EUR": (130, 45, 30, 1),
            "GBP": (120, 45, 30, 1),
            "JPY": (15000, 5000, 3000, 1000),
            "KRW": (150000, 50000, 30000, 10000),
            "IDR": (1500000, 500000, 300000, 100000),
            "VND": (1200000, 400000, 250000, 100000),
            "THB": (2500, 800, 500, 100),
            "SGD": (180, 60, 35, 10),
            "MYR": (450, 140, 80, 10),
            "AED": (400, 130, 80, 10),
            "CNY": (800, 250, 120, 10),
            "LKR": (12000, 4000, 2000, 1000),
            "NPR": (5000, 1800, 1000, 100),
            "BDT": (5000, 1600, 900, 100),
            "PKR": (8000, 2500, 1500, 100),
            "AUD": (200, 65, 40, 10),
            "CAD": (180, 60, 35, 10),
            "NZD": (200, 65, 40, 10),
            "CHF": (180, 70, 45, 10),
            "SEK": (1400, 450, 250, 100),
            "NOK": (1500, 500, 300, 100),
            "DKK": (900, 300, 180, 100),
            "TRY": (3500, 1000, 500, 100),
            "ZAR": (1800, 600, 350, 100),
            "BRL": (600, 200, 100, 10),
            "MXN": (2500, 800, 500, 100),
            "SAR": (500, 160, 100, 10),
            "QAR": (450, 150, 100, 10),
            "OMR": (50, 18, 12, 1),
            "KWD": (45, 15, 10, 1),
            "PHP": (4500, 1500, 900, 100),
            "RUB": (6000, 2000, 1200, 100),
            "EGP": (2500, 800, 500, 100),
            "ARS": (80000, 25000, 15000, 1000),
            "CZK": (2500, 800, 500, 100),
            "PLN": (500, 180, 100, 10),
            "ILS": (500, 180, 120, 10),
            "TWD": (4000, 1300, 800, 100),
            "HKD": (1000, 350, 200, 10),
            "KHR": (600000, 180000, 120000, 10000),
            "LAK": (1500000, 500000, 300000, 10000),
            "MMK": (100000, 35000, 20000, 1000),
            "MAD": (700, 220, 130, 10),
            "KES": (8000, 2500, 1500, 100),
            "HUF": (45000, 15000, 9000, 1000),
            "RON": (350, 120, 70, 10),
            "ISK": (18000, 6000, 3500, 1000),
            "PEN": (400, 130, 80, 10),
            "COP": (250000, 80000, 50000, 10000),
            "CLP": (70000, 25000, 15000, 1000),
        }
        return profiles.get(currency_code, profiles["INR"])

    def _trip_day_count(self, trip: Trip) -> int:
        start_date = getattr(trip, "start_date", None)
        end_date = getattr(trip, "end_date", None)
        if isinstance(start_date, date) and isinstance(end_date, date):
            return max(1, (end_date - start_date).days + 1)
        return 1

    def _round_up(self, amount: float, unit: int) -> int:
        """Round estimates to a practical unit for the destination currency."""
        return int(math.ceil(amount / unit) * unit) if amount > 0 else 0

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
