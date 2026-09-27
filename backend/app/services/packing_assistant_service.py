"""Service for smart packing list generation and fallback recommendations."""
from __future__ import annotations

import json
import logging
from datetime import date
from typing import Any, Dict, Optional

from app.services.ai_service import AIService

logger = logging.getLogger(__name__)

PACKING_SYSTEM_PROMPT = """You are an expert travel packing assistant. Return ONLY valid JSON with a compact packing list tailored to the traveler. Do not include additional text."""


class PackingAssistantService:
    """Generate AI-powered packing suggestions and fallback recommendations."""

    def __init__(self) -> None:
        self.ai_service = AIService()

    def infer_season(self, start_date: date) -> str:
        month = start_date.month
        if month in (12, 1, 2):
            return "winter"
        if month in (3, 4, 5):
            return "spring"
        if month in (6, 7, 8):
            return "summer"
        return "autumn"

    def _normalize_preferences(self, preferences: Optional[Dict[str, Any]] = None) -> str:
        if not preferences:
            return ""

        segments: list[str] = []
        travel_style = preferences.get("travel_style")
        preferred_pace = preferences.get("preferred_pace")
        dietary = preferences.get("dietary_restrictions") or []

        if travel_style:
            segments.append(f"{travel_style.capitalize()} travel style")
        if preferred_pace:
            segments.append(f"{preferred_pace} pace")
        if dietary:
            segments.append(f"dietary restrictions: {', '.join(dietary)}")

        return "; ".join(segments)

    def _build_prompt(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        weather_conditions: Optional[str],
        preferences: Optional[Dict[str, Any]],
        travelers: int,
    ) -> str:
        total_days = max(1, (end_date - start_date).days + 1)
        season = self.infer_season(start_date)
        prompt = [
            f"Destination: {destination}",
            f"Season: {season}",
            f"Trip duration: {total_days} day(s)",
            f"Travelers: {travelers}",
            f"Travel dates: {start_date.isoformat()} to {end_date.isoformat()}",
        ]
        if weather_conditions:
            prompt.append(f"Expected weather: {weather_conditions}")
        preferences_summary = self._normalize_preferences(preferences)
        if preferences_summary:
            prompt.append(f"Traveler preferences: {preferences_summary}")
        prompt.append(
            "Return ONLY valid JSON. The object must include:\n"
            "- items: an array of objects with item_name, category, and reason\n"
            "- recommendations: an array of 2 short packing tips\n"
            "- weather_summary: a short sentence about how the weather affects packing\n"
            "- season: the inferred season\n"
            "- destination: the trip destination\n"
            "- trip_duration_days: total days of the trip\n"
            "- travelers: number of travelers\n"
            "- preferences_summary: a short summary of traveler preferences if available\n"
            "Use categories: clothing, toiletries, documents, electronics, accessories, health, weather, other."
        )
        prompt.append(
            "Example format: {\n  \"items\": [{\"item_name\": \"Light jacket\", \"category\": \"clothing\", \"reason\": \"Cool evenings in spring\"}],\n  \"recommendations\": [\"Pack a reusable water bottle.\"],\n  \"weather_summary\": \"Cool mornings and light rain.\",\n  \"season\": \"spring\",\n  \"destination\": \"Paris\",\n  \"trip_duration_days\": 5,\n  \"travelers\": 2,\n  \"preferences_summary\": \"Adventure travelers who prefer a packed pace.\"\n}"
        )
        return "\n\n".join([part for part in prompt if part])

    def _validate_ai_response(self, raw: str) -> Dict[str, Any]:
        if not raw:
            raise ValueError("Empty AI response")
        cleaned = self.ai_service._clean_json_response(raw)
        data = json.loads(cleaned)
        if not isinstance(data, dict):
            raise ValueError("Invalid packing JSON response")
        if "items" not in data or not isinstance(data["items"], list):
            raise ValueError("Packing response must include a valid items array")
        if "recommendations" not in data or not isinstance(data["recommendations"], list):
            raise ValueError("Packing response must include a valid recommendations array")
        return data

    def _fallback_items(
        self,
        destination: str,
        season: str,
        total_days: int,
        weather_conditions: Optional[str],
        preferences: Optional[Dict[str, Any]],
        travelers: int,
    ) -> Dict[str, Any]:
        weather_summary = weather_conditions or f"Typical {season} travel conditions in {destination}"
        base_items = [
            {"item_name": "Passport / ID", "category": "documents", "reason": "Required for travel and check-in."},
            {"item_name": "Phone charger", "category": "electronics", "reason": "Keep your devices powered."},
            {"item_name": "Comfortable walking shoes", "category": "clothing", "reason": "Essential for exploring daily."},
            {"item_name": "Reusable water bottle", "category": "accessories", "reason": "Stay hydrated during sightseeing."},
        ]

        if season == "winter":
            base_items.extend([
                {"item_name": "Warm coat", "category": "clothing", "reason": "Protects from cold temperatures."},
                {"item_name": "Gloves and scarf", "category": "clothing", "reason": "Comfort for chilly evenings."},
            ])
        elif season == "summer":
            base_items.extend([
                {"item_name": "Lightweight layers", "category": "clothing", "reason": "Stay comfortable in warm weather."},
                {"item_name": "Sun protection", "category": "health", "reason": "Protect from sun exposure."},
            ])
        else:
            base_items.append(
                {"item_name": "Light rain jacket", "category": "weather", "reason": "Useful for variable spring/autumn weather."}
            )

        if total_days > 7:
            base_items.append(
                {"item_name": "Extra socks", "category": "clothing", "reason": "Longer trips need more wardrobe flexibility."}
            )
        if total_days > 3:
            base_items.append(
                {"item_name": "Laundry kit", "category": "toiletries", "reason": "Wash small items on longer trips to pack lighter."}
            )

        if travelers > 1:
            base_items.append(
                {"item_name": "Shared first aid kit", "category": "health", "reason": "Useful for the whole group during active travel."}
            )

        if preferences and preferences.get("travel_style") == "adventure":
            base_items.append(
                {"item_name": "Day pack", "category": "accessories", "reason": "Handy for hikes and day trips."}
            )
        if preferences and preferences.get("preferred_pace") == "packed":
            base_items.append(
                {"item_name": "Portable phone power bank", "category": "electronics", "reason": "Keeps devices charged during busy days."}
            )

        if preferences and preferences.get("dietary_restrictions"):
            base_items.append(
                {"item_name": "Snack options for dietary needs", "category": "health", "reason": "Keep travel-friendly snacks on hand for dietary restrictions."}
            )

        recommendations = [
            "Pack items in layers to adapt to weather changes.",
            "Use travel-sized toiletries to save space and stay organized.",
        ]

        if weather_conditions and any(keyword in weather_conditions.lower() for keyword in ("rain", "humid", "wind")):
            recommendations.append("Keep a compact umbrella or waterproof layer close at hand.")

        return {
            "items": base_items,
            "recommendations": recommendations,
            "weather_summary": weather_summary,
        }

    async def generate_packing_list(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        weather_conditions: Optional[str] = None,
        preferences: Optional[Dict[str, Any]] = None,
        travelers: int = 1,
    ) -> Dict[str, Any]:
        """Generate packing items either via AI or through fallback heuristics."""
        season = self.infer_season(start_date)
        total_days = max(1, (end_date - start_date).days + 1)
        prompt = self._build_prompt(
            destination=destination,
            start_date=start_date,
            end_date=end_date,
            weather_conditions=weather_conditions,
            preferences=preferences,
            travelers=travelers,
        )

        preferences_summary = self._normalize_preferences(preferences)
        try:
            raw, _ = await self.ai_service._call_llm_with_usage(
                system_prompt=PACKING_SYSTEM_PROMPT,
                user_prompt=prompt,
                temperature=0.6,
                max_tokens=800,
                response_format={"type": "json_object"},
            )
            data = self._validate_ai_response(raw)
            data["weather_summary"] = data.get("weather_summary") or (weather_conditions or f"Typical {season} conditions")
            data["season"] = season
            data["recommendations"] = self._normalize_recommendations(data.get("recommendations"))
            data["destination"] = destination
            data["trip_duration_days"] = total_days
            data["travelers"] = travelers
            data["preferences_summary"] = data.get("preferences_summary") or preferences_summary
            return data
        except Exception as exc:
            logger.warning("AI packing generation failed, using fallback: %s", exc)
            fallback = self._fallback_items(
                destination=destination,
                season=season,
                total_days=total_days,
                weather_conditions=weather_conditions,
                preferences=preferences,
                travelers=travelers,
            )
            fallback["season"] = season
            fallback["destination"] = destination
            fallback["trip_duration_days"] = total_days
            fallback["travelers"] = travelers
            fallback["preferences_summary"] = preferences_summary
            return fallback

    def _normalize_recommendations(self, recommendations: Optional[list[Any]]) -> list[str]:
        if not recommendations:
            return []
        normalized: list[str] = []
        for entry in recommendations:
            if isinstance(entry, str) and entry.strip():
                normalized.append(entry.strip())
        return normalized[:3]
