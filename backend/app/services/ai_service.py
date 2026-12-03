"""AI service: structured prompt building + OpenAI API calls + validation."""
from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

import httpx
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion
from pydantic import ValidationError

from app.core.config import settings
from app.core.currencies import currency_code_for_destination, currency_symbol
from app.schemas.ai import (
    AIActivityLocation,
    AIItineraryDay,
    AIItineraryResponse,
    AIRefinementResponse,
    AIVariantResponse,
    AIVariantsResponse,
)
from app.services.local_activities_service import get_nearby_activities

# Type for token usage tracking
class TokenUsage:
    """Track token usage for cost calculation."""
    def __init__(self, input_tokens: int, output_tokens: int):
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.total_tokens = input_tokens + output_tokens

logger = logging.getLogger(__name__)

CHENNAI_HIGHLIGHTS = (
    "Kapaleeshwarar Temple",
    "Marina Beach",
    "Fort St. George",
    "San Thome Basilica",
    "Government Museum",
    "Valluvar Kottam",
    "MGR Memorial",
)

# ── System Prompt ───────────────────────────────────────────────────

ITINERARY_SYSTEM_PROMPT = """You are an expert travel planner AI. Your task is to create detailed, personalized day-by-day travel itineraries.

RULES:
1. Return ONLY valid JSON matching the exact schema provided
2. Plan 2-6 activities per day with realistic times (HH:MM format); follow the user's preferred pace and reduce the daily load for accessibility needs
3. Activities should be diverse and match the user's interests
4. Include meal suggestions for each day
5. Treat the budget as the total for the whole traveler group and plan within the suggested allocation in the user request
6. Activity costs should be approximate entry/activity fees in the destination's local currency for the whole group; never present estimates as live prices
7. Spread activities logically across the day (9:00 to 21:00) with time for meals, rest, and travel
8. Use real named places for this destination; prefer supplied OpenStreetMap places when available
9. Include a variety of sightseeing, cultural, nature, market, and food activities that match the user's interests
10. Consider walking/transit time between nearby locations and avoid overloading each day
11. Make descriptions engaging and specific (not generic)
12. Use distinct named places and activities across the whole trip; never repeat a venue, activity title, or generic placeholder on another day
13. Keep each day's stops geographically compact and do not invent opening hours, entry fees, or coordinates

OUTPUT FORMAT: Return a JSON object with a "days" array. Each day must have:
- day (int): Day number
- title (str): Themed title
- activities (array): Each with id, time, title, description, type, cost, location {lat, lng, name}, duration
- estimated_cost (int): Sum of activity fees for that day only; exclude accommodation, three meals, and local transport, which are estimated separately
- meals {breakfast, lunch, dinner}: Meal suggestions
- location {lat, lng, name}: Primary location

ACTIVITY TYPES (use exactly these): sightseeing, food, adventure, relaxation, culture, shopping, nightlife, transit

IMPORTANT: Return ONLY the JSON. No markdown, no explanation, no code blocks."""

REFINEMENT_SYSTEM_PROMPT = """You are a travel planner AI helping refine an existing itinerary.

RULES:
1. You will receive the current itinerary as context + a user's instruction
2. Return ONLY the modified days as JSON
3. Preserve unmodified activities unless the user explicitly asks to change them
4. Keep the same output schema structure
5. If the user asks to add activities, maintain the existing schedule flow
6. Provide a brief summary of what changed

OUTPUT FORMAT:
{
  "modified_days": [ /* only changed days, same schema as before */ ],
  "summary": "Brief description of changes"
}

Return ONLY JSON. No markdown, no explanation."""

VARIANT_SYSTEM_PROMPT = """You are a travel planner AI creating three budget-tier variants of a trip.

RULES:
1. Create the same trip at three budget levels: Budget, Mid-Range, Luxury
2. Budget: hostels, street food, public transit, free/low-cost activities
3. Mid-Range: boutique hotels, local restaurants, mix of transit/taxi, popular attractions
4. Luxury: 5-star hotels, fine dining, private transfers, VIP experiences
5. Return JSON with "tier_name", "total_cost_estimate", "highlights" array, and "days" array

Return ONLY JSON. No markdown, no explanation."""


class AIService:
    """Service for AI-powered itinerary generation and refinement."""

    def __init__(self):
        self.provider = settings.AI_PROVIDER.lower()
        self.model = settings.OPENAI_MODEL if self.provider == "openai" else settings.GEMINI_MODEL
        if self.provider == "openai":
            openai_api_key = settings.OPENAI_API_KEY
            self.openai_client = None
            if openai_api_key:
                try:
                    self.openai_client = AsyncOpenAI(
                        api_key=openai_api_key,
                        base_url=settings.OPENAI_API_BASE_URL,
                    )
                except Exception as exc:  # pragma: no cover - defensive for env mismatches
                    logger.warning("OpenAI client initialization failed: %s", exc)
                    self.openai_client = None
        else:
            self.openai_client = None

    # ── Core LLM Call ────────────────────────────────────────────────

    async def _call_openai_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4000,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> tuple[str, Optional[TokenUsage]]:
        """Make an async call to the OpenAI chat endpoint and return content + usage."""
        if not self.openai_client:
            raise RuntimeError("OpenAI client is not configured")

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            kwargs["response_format"] = response_format

        completion: ChatCompletion = await self.openai_client.chat.completions.create(**kwargs)
        content = completion.choices[0].message.content
        if isinstance(content, (dict, list)):
            content = json.dumps(content)
        if not content:
            raise RuntimeError("Empty response from AI")

        usage = None
        if completion.usage is not None:
            usage = TokenUsage(
                input_tokens=completion.usage.prompt_tokens or 0,
                output_tokens=completion.usage.completion_tokens or 0,
            )

        return content.strip(), usage

    async def _call_gemini_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4000,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> tuple[str, Optional[TokenUsage]]:
        """Call Google Gemini's generateContent endpoint and return content + usage."""
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("Gemini API key is not configured")

        prompt_text = f"{system_prompt}\n\n{user_prompt}".strip()
        model_name = self.model if self.model.startswith("models/") else f"models/{self.model}"
        url = f"{settings.GEMINI_API_URL}/{model_name}:generateContent"
        body = {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        headers = {"Content-Type": "application/json"}
        params = {"key": settings.GEMINI_API_KEY}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, params=params, json=body, headers=headers)
            response.raise_for_status()
            data = response.json()

        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemini returned no candidates")

        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            raise RuntimeError("Gemini returned an empty response")

        content = "".join(
            part.get("text", "") for part in parts if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
        if not content:
            raise RuntimeError("Gemini returned an empty output")

        usage = None
        usage_metadata = data.get("usageMetadata") or {}
        if usage_metadata:
            usage = TokenUsage(
                input_tokens=usage_metadata.get("promptTokenCount", 0) or 0,
                output_tokens=usage_metadata.get("candidatesTokenCount", 0) or 0,
            )

        return content.strip(), usage

    async def _call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4000,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Make an async call to the configured AI provider and return content."""
        try:
            if self.provider == "openai":
                content, _ = await self._call_openai_llm(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format,
                )
            elif self.provider == "gemini":
                content, _ = await self._call_gemini_llm(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format,
                )
            else:
                raise RuntimeError(f"Unsupported AI provider: {self.provider}")
            return content
        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            raise RuntimeError(f"AI service unavailable: {str(e)}")

    async def _call_llm_with_usage(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4000,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> tuple[str, TokenUsage]:
        """Make an async call to the configured AI provider and return content + token usage."""
        try:
            if self.provider == "openai":
                content, usage = await self._call_openai_llm(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format,
                )
            elif self.provider == "gemini":
                content, usage = await self._call_gemini_llm(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format=response_format,
                )
            else:
                raise RuntimeError(f"Unsupported AI provider: {self.provider}")

            if usage is None:
                usage = TokenUsage(input_tokens=0, output_tokens=0)

            return content, usage
        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            raise RuntimeError(f"AI service unavailable: {str(e)}")

    def _clean_json_response(self, raw: str) -> str:
        """Strip markdown code fences and clean the JSON response."""
        raw = raw.strip()
        # Remove markdown code fences
        if raw.startswith("```json"):
            raw = raw[7:]
        elif raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        return raw.strip()

    def _parse_json(self, raw: str | dict) -> dict:
        """Parse and return JSON dict, or raise."""
        if isinstance(raw, dict):
            return raw
        cleaned = self._clean_json_response(raw)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}\nRaw: {cleaned[:500]}")
            raise

    def build_fallback_itinerary(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        budget: int,
        interests: List[str],
        travelers: int,
        preferences: Optional[Dict[str, Any]] = None,
        nearby_places: Optional[List[Dict[str, Any]]] = None,
    ) -> AIItineraryResponse:
        """Create a varied itinerary, preferring named nearby places when available."""
        num_days = max(1, (end_date - start_date).days + 1)
        destination_name = destination or "your destination"
        profile_experience_map = {
            "local_food": "food",
            "nature": "nature",
            "history": "culture",
            "architecture": "culture",
            "photography": "sightseeing",
            "hidden_gems": "sightseeing",
            "wellness": "relaxation",
            "nightlife": "nightlife",
            "shopping": "shopping",
        }
        experience_preferences = (preferences or {}).get("experience_preferences") or []
        interest_words = {interest.casefold() for interest in interests}
        interest_words.update(
            profile_experience_map[value]
            for value in experience_preferences
            if value in profile_experience_map
        )
        accessibility_needs = set((preferences or {}).get("accessibility_needs") or [])
        reduced_activity_load = bool(
            accessibility_needs.intersection({"low_walking", "senior_friendly"})
        )

        def place_activity_type(category: str) -> str:
            category_lower = category.casefold()
            if any(word in category_lower for word in ("restaurant", "cafe", "food", "street")):
                return "food"
            if any(word in category_lower for word in ("nightlife", "nightclub", "bar", "pub")):
                return "nightlife"
            if any(word in category_lower for word in ("park", "nature", "outdoor", "garden")):
                return "relaxation"
            if any(word in category_lower for word in ("museum", "gallery", "historic", "worship", "theatre", "arts")):
                return "culture"
            if any(word in category_lower for word in ("market", "shopping")):
                return "shopping"
            if any(word in category_lower for word in ("theme park", "sports", "adventure")):
                return "adventure"
            return "sightseeing"

        unique_places = []
        seen_places = set()
        for place in nearby_places or []:
            name = str(place.get("name") or "").strip()
            key = name.casefold()
            if name and key not in seen_places:
                seen_places.add(key)
                unique_places.append({**place, "name": name})

        if "chennai" in destination.casefold():
            def chennai_priority(place: Dict[str, Any]) -> int:
                place_name = str(place.get("name") or "").casefold()
                return next(
                    (
                        index
                        for index, highlight in enumerate(CHENNAI_HIGHLIGHTS)
                        if highlight.casefold() in place_name
                    ),
                    len(CHENNAI_HIGHLIGHTS),
                )

            unique_places.sort(key=chennai_priority)

        morning_preferences = ["culture", "sightseeing", "adventure", "relaxation"]
        afternoon_preferences = ["relaxation", "sightseeing", "culture", "shopping", "adventure"]
        if interest_words.intersection({"nature", "adventure", "outdoors"}):
            morning_preferences = ["adventure", "relaxation", "sightseeing", "culture"]
            afternoon_preferences = ["relaxation", "adventure", "sightseeing", "culture", "shopping"]
        if "shopping" in interest_words:
            afternoon_preferences = ["shopping"] + [
                activity_type for activity_type in afternoon_preferences if activity_type != "shopping"
            ]
        if "food" in interest_words:
            afternoon_preferences.append("food")
        evening_preferences = ["nightlife", *afternoon_preferences] if "nightlife" in interest_words else afternoon_preferences

        food_places = [
            place
            for place in unique_places
            if place_activity_type(str(place.get("category") or "")) == "food"
        ]
        place_pool = (
            list(unique_places)
            if "food" in interest_words
            else [place for place in unique_places if place not in food_places]
        )
        midday_preferences = ["culture", "sightseeing", "adventure", "relaxation", "shopping"]

        def select_place(preferred_types: List[str]) -> Optional[Dict[str, Any]]:
            for activity_type in preferred_types:
                for index, place in enumerate(place_pool):
                    if place_activity_type(str(place.get("category") or "")) == activity_type:
                        return place_pool.pop(index)
            if "food" not in preferred_types:
                for index, place in enumerate(place_pool):
                    if place_activity_type(str(place.get("category") or "")) != "food":
                        return place_pool.pop(index)
            return None

        generic_slots = {
            "morning": [
                ("Heritage architecture visit", "Explore a compact heritage area at a comfortable pace."),
                ("Local history collection", "Allow time for a relaxed visit to a local history collection."),
                ("Civic landmark surroundings", "Explore the public streets around a landmark after confirming access."),
                ("Arts and craft quarter", "Browse a local gallery or artisan area and check visitor access."),
                ("Historic street circuit", "Follow a short, walkable route between public buildings."),
            ],
            "midday": [
                ("Local heritage gallery", "Explore a mapped gallery and check its visitor hours."),
                ("Temple architecture visit", "Visit a mapped place of worship and confirm visitor access."),
                ("Town museum collection", "Allow time to explore a mapped museum."),
                ("Public garden circuit", "Take a relaxed circuit through a mapped public garden."),
                ("Historic fort grounds", "Explore a mapped historic site after checking access."),
            ],
            "afternoon": [
                ("Public garden pause", "Choose a mapped green space for a shaded break before evening."),
                ("Scenic viewpoint visit", "Check access and weather before visiting a nearby viewpoint."),
                ("Gallery and shopping street", "Pair a gallery with a nearby shopping area after confirming both locations."),
                ("Local performance listing", "Check current venue listings before planning an evening performance."),
                ("Accessible nature trail", "Choose a mapped trail and allow time to return before dark."),
            ],
            "evening": [
                ("Temple tank sunset", "Check local access and evening timings before visiting."),
                ("Riverside promenade", "Confirm the public access point and return route before setting out."),
                ("Neighbourhood arts venue", "Check current opening information for an arts venue in the area."),
                ("Town viewpoint", "Choose a mapped public viewpoint and confirm access before dusk."),
                ("Community market browse", "Check the market's current operating hours before visiting."),
            ],
        }
        time_patterns = [
            ("09:00", "12:30", "16:00"),
            ("08:30", "13:00", "15:30"),
            ("09:30", "12:00", "17:00"),
            ("08:30", "12:30", "16:30"),
            ("09:00", "13:00", "17:30"),
        ]
        day_themes = [
            "Landmarks and local flavours",
            "Museums and green spaces",
            "Markets and neighbourhood culture",
            "Architecture and an easy outdoors break",
            "Local arts and scenic time",
        ]
        meal_suggestions = [
            {
                "breakfast": "Try a nearby breakfast cafe or your accommodation's breakfast.",
                "lunch": "Choose a well-reviewed restaurant close to the morning route.",
                "dinner": "Keep dinner near your stay to avoid unnecessary late travel.",
            },
            {
                "breakfast": "Have breakfast near the first stop and check its opening time.",
                "lunch": "Look for a regional set meal close to the day's activities.",
                "dinner": "Choose a local restaurant with options that fit your dietary needs.",
            },
            {
                "breakfast": "Pick a cafe on the way to the day's first neighborhood.",
                "lunch": "Take a relaxed lunch break near the market or museum area.",
                "dinner": "Plan dinner near a well-connected transit stop.",
            },
            {
                "breakfast": "Have a light breakfast close to your accommodation.",
                "lunch": "Try a popular local lunch option and allow time to rest afterward.",
                "dinner": "Choose an accessible restaurant and confirm its hours in advance.",
            },
            {
                "breakfast": "Start with a nearby cafe or a simple meal at your stay.",
                "lunch": "Keep lunch within the same area as the day's main stops.",
                "dinner": "Leave the evening flexible for a nearby local dining option.",
            },
        ]
        def meals_for_day(day_index: int) -> Dict[str, str]:
            cafe_places = [
                place for place in food_places
                if "cafe" in str(place.get("category") or "").casefold()
            ]
            restaurants = [
                place for place in food_places
                if place not in cafe_places
            ]
            breakfast = meal_suggestions[(day_index - 1) % len(meal_suggestions)]["breakfast"]
            lunch = meal_suggestions[(day_index - 1) % len(meal_suggestions)]["lunch"]
            dinner = meal_suggestions[(day_index - 1) % len(meal_suggestions)]["dinner"]
            num_days_for_meals = max(1, (end_date - start_date).days + 1)
            if len(cafe_places) >= num_days_for_meals:
                cafe = cafe_places[(day_index - 1) % len(cafe_places)]
                breakfast = (
                    f"Breakfast option: {cafe['name']}. Confirm breakfast service and today's hours."
                )
            if len(restaurants) >= num_days_for_meals * 2:
                meal_index = (day_index - 1) * 2
                lunch_place = restaurants[meal_index]
                dinner_place = restaurants[meal_index + 1]
                lunch = (
                    f"Lunch option: {lunch_place['name']}. Check the current menu and opening hours."
                )
                dinner = (
                    f"Dinner option: {dinner_place['name']}. Check the current menu and opening hours."
                )
            restrictions = (preferences or {}).get("dietary_restrictions") or []
            if restrictions:
                dietary_note = (
                    f" Confirm ingredients and preparation meet {', '.join(restrictions)} needs, "
                    "including cross-contact requirements."
                )
                breakfast += dietary_note
                lunch += dietary_note
                dinner += dietary_note
            return {"breakfast": breakfast, "lunch": lunch, "dinner": dinner}

        def personalize_description(description: str) -> str:
            guidance = []
            if accessibility_needs.intersection({"low_walking", "senior_friendly"}):
                guidance.append("Keep the walk short and allow time for a rest.")
            if accessibility_needs.intersection({"step_free", "wheelchair_accessible"}):
                guidance.append("Confirm step-free and wheelchair access with the venue before visiting.")
            if "sensory_friendly" in accessibility_needs:
                guidance.append("Choose a quieter visiting time where possible.")
            if "family_friendly" in accessibility_needs:
                guidance.append("Confirm the activity is suitable for the travelers' ages.")
            transport = (preferences or {}).get("preferred_transport")
            if transport:
                guidance.append(
                    f"Prefer {transport.replace('_', ' ')} for this transfer where practical; confirm local availability."
                )
            if (preferences or {}).get("sustainability_priority"):
                guidance.append("Prefer a lower-impact transfer and locally owned options where practical.")
            return " ".join([description, *guidance])

        days: list[AIItineraryDay] = []
        used_activity_titles = set()
        for day_index in range(1, num_days + 1):
            times = time_patterns[(day_index - 1) % len(time_patterns)]
            slots = [
                ("morning", times[0], "2 hours", morning_preferences),
                ("midday", times[1], "1.5 hours", midday_preferences),
            ]
            if not reduced_activity_load:
                slots.append((
                    "afternoon" if day_index % 2 else "evening",
                    times[2],
                    "1.5 hours",
                    evening_preferences if day_index % 2 == 0 else afternoon_preferences,
                ))
            activities = []
            for slot_index, (slot_name, activity_time, duration, preferred_types) in enumerate(slots):
                place = select_place(preferred_types)
                if place:
                    title = place["name"]
                    category = str(place.get("category") or "local attraction")
                    activity_type = place_activity_type(category)
                    description = personalize_description(
                        f"Visit this mapped {category.lower()} near {destination_name}. "
                        "Confirm current opening hours, entry rules, and fees before setting out."
                    )
                    location = None
                    if place.get("lat") is not None and place.get("lon") is not None:
                        location = {
                            "lat": float(place["lat"]),
                            "lng": float(place["lon"]),
                            "name": title,
                        }
                else:
                    title, description = generic_slots[slot_name][(day_index - 1) % 5]
                    activity_type = (
                        "relaxation" if slot_name in {"afternoon", "evening"} and "nature" in interest_words
                        else "sightseeing" if slot_name == "morning"
                        else "culture"
                    )
                    description = personalize_description(
                        f"{description} Check local access and travel time for {destination_name}."
                    )
                    location = None

                if title.casefold() in used_activity_titles:
                    title = f"{title} - Day {day_index}"
                used_activity_titles.add(title.casefold())
                activities.append(
                    {
                        "id": f"activity-{day_index}-{slot_index}",
                        "time": activity_time,
                        "title": title,
                        "description": description,
                        "type": activity_type,
                        "cost": 0,
                        "location": location,
                        "duration": duration,
                    }
                )

            first_location = next((activity["location"] for activity in activities if activity["location"]), None)
            days.append(
                AIItineraryDay(
                    day=day_index,
                    title=f"Day {day_index}: {day_themes[(day_index - 1) % len(day_themes)]}",
                    activities=activities,
                    estimated_cost=sum(activity["cost"] for activity in activities),
                    meals=meals_for_day(day_index),
                    location=first_location,
                )
            )

        return AIItineraryResponse(days=days)

    async def _fetch_nearby_places(self, destination: str) -> List[Dict[str, Any]]:
        try:
            return await asyncio.wait_for(
                get_nearby_activities(destination, radius_meters=20000),
                timeout=12,
            )
        except (asyncio.TimeoutError, httpx.HTTPError, RuntimeError, ValueError) as exc:
            logger.warning("Nearby place lookup failed for itinerary: %s", exc)
            return []

    async def build_realistic_fallback_itinerary(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        budget: int,
        interests: List[str],
        travelers: int,
        preferences: Optional[Dict[str, Any]] = None,
        nearby_places: Optional[List[Dict[str, Any]]] = None,
    ) -> tuple[AIItineraryResponse, bool]:
        """Add mapped OpenStreetMap places to the fallback plan when lookup succeeds."""
        if nearby_places is None:
            nearby_places = await self._fetch_nearby_places(destination)
        if not nearby_places:
            raise ValueError(
                "No nearby map listings are available to build an itinerary with exact places. "
                "Retry when the place search is available."
            )

        itinerary = self.build_fallback_itinerary(
            destination=destination,
            start_date=start_date,
            end_date=end_date,
            budget=budget,
            interests=interests,
            travelers=travelers,
            preferences=preferences,
            nearby_places=nearby_places,
        )
        self._attach_mapped_locations(
            itinerary,
            nearby_places,
            budget=budget,
            travelers=travelers,
        )
        self._ensure_mapped_activity_stops(itinerary, nearby_places)
        self._ensure_mapped_meals(itinerary)
        self._ensure_budget_fit(
            itinerary,
            budget,
            (end_date - start_date).days + 1,
        )
        return itinerary, bool(nearby_places)

    # ── Trip Generation ──────────────────────────────────────────────

    def _build_generation_prompt(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        budget: int,
        interests: List[str],
        travelers: int,
        preferences: Optional[Dict[str, Any]] = None,
        nearby_places: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """Build the user prompt for itinerary generation."""
        num_days = (end_date - start_date).days + 1
        currency_code = currency_code_for_destination(destination)
        symbol = currency_symbol(currency_code)

        prompt_parts = [
            f"Create a {num_days}-day itinerary for {destination}.",
            f"Dates: {start_date} to {end_date}",
            f"Destination currency: {currency_code}. Budget: {symbol}{budget} total for {travelers} traveler(s).",
            f"Interests: {', '.join(interests)}",
            f"Number of days: {num_days}",
            (
                "Suggested total-budget split for the whole group: 25% transport, 30% accommodation, "
                "25% meals, 15% activities/entry fees, 5% reserve. Keep the sum of activity fees "
                f"for each day within its share (about {symbol}{budget * 15 // (100 * num_days)}). "
                "These are planning estimates, not live prices."
            ),
        ]

        if preferences:
            if preferences.get("travel_style"):
                style_guidance = {
                    "budget": "favor free or low-cost attractions and affordable local options",
                    "luxury": "prioritize premium experiences, comfort, and convenient transfers",
                    "adventure": "prioritize active outdoor and distinctive experiences",
                    "relaxed": "keep the schedule comfortable with downtime between stops",
                }
                style = preferences["travel_style"]
                prompt_parts.append(
                    f"Travel style: {style}; {style_guidance.get(style, 'personalize the experience accordingly')}."
                )
            if preferences.get("preferred_pace"):
                pace = preferences["preferred_pace"]
                pace_guidance = {
                    "relaxed": "2-3 meaningful activities per day with generous rest time",
                    "moderate": "3-4 activities per day with balanced breaks",
                    "packed": "5-6 activities per day while preserving realistic travel and meal breaks",
                }
                prompt_parts.append(
                    f"Preferred pace: {pace}. Plan {pace_guidance.get(pace, pace)}."
                )
            if preferences.get("dietary_restrictions"):
                restrictions = preferences["dietary_restrictions"]
                if restrictions:
                    prompt_parts.append(
                        f"Dietary restrictions: {', '.join(restrictions)}. Ensure every meal suggestion "
                        "fits these restrictions and advise confirming ingredients and cross-contact."
                    )
            if preferences.get("experience_preferences"):
                experiences = ", ".join(
                    value.replace("_", " ")
                    for value in preferences["experience_preferences"]
                )
                prompt_parts.append(f"Experiences to prioritize: {experiences}")
            if preferences.get("accessibility_needs"):
                needs = ", ".join(
                    value.replace("_", " ")
                    for value in preferences["accessibility_needs"]
                )
                prompt_parts.append(
                    f"Accessibility and comfort needs: {needs}. Respect these needs in routes and venues, "
                    "and reduce daily activity load to 2-3 activities when low walking or senior-friendly "
                    "support is selected. Accessibility takes priority over a packed pace."
                )
            if preferences.get("preferred_transport"):
                transport = preferences["preferred_transport"].replace("_", " ")
                prompt_parts.append(
                    f"Preferred transport: {transport}. Use it for suggested transfers where practical "
                    "and note when local availability should be confirmed."
                )
            if preferences.get("sustainability_priority"):
                prompt_parts.append(
                    "Sustainability is a priority: prefer lower-impact transport, locally owned businesses, and responsible wildlife experiences."
                )

        prompt_parts.append(
            "\nGenerate a complete day-by-day itinerary with named, destination-specific places. "
            "Do not repeat an activity title, venue, or meal suggestion on another day. Never use "
            "generic titles such as 'orientation walk', 'local food stop', or 'food focus'. Meal "
            "suggestions must name a destination-relevant dish or a known venue when possible; "
            "do not invent restaurant names. Keep each day's route geographically compact, include "
            "realistic meal/rest/transit breaks, and do not invent opening hours, entry fees, or coordinates. "
            "Only attach a map location when its exact place name matches a supplied map listing; otherwise "
            "set location to null and make clear that the exact venue or pin needs confirmation. "
            "When an entry fee is unknown, estimate a reasonable amount from the venue type and traveler count; label it as an estimate."
        )
        if "chennai" in destination.casefold():
            prompt_parts.append(
                "\nFor Chennai, lead with its most important feasible sightseeing highlights on Day 1, "
                "then continue with other distinct sights on later days. Prioritize Kapaleeshwarar Temple, "
                "Marina Beach, Fort St. George, San Thome Basilica, Government Museum, Valluvar Kottam, "
                "and MGR Memorial when they fit the trip length and nearby-place data. Group stops by "
                "neighborhood to avoid long cross-city transfers, and do not assume opening hours or access."
            )
        if nearby_places:
            food_places = [
                place for place in nearby_places
                if any(
                    category in str(place.get("category") or "").casefold()
                    for category in ("restaurant", "cafe", "food", "market")
                )
            ]
            other_places = [place for place in nearby_places if place not in food_places]
            prompt_places = food_places[:12] + other_places[:24]
            place_facts = [
                {
                    key: place[key]
                    for key in ("name", "category", "address", "lat", "lon", "cuisine", "opening_hours", "fee", "charge", "map_url", "source")
                    if place.get(key) is not None
                }
                for place in prompt_places
            ]
            prompt_parts.append(
                "\nUse these community-maintained OpenStreetMap listings as the real nearby venue source. "
                "For a mapped stop, use the exact listed name and coordinates; do not select an unlisted "
                "venue or invent a pin. Use listed opening hours, fees, address, and map URL only as "
                "community-maintained information, not verified venue facts. For nature interests, choose "
                "mapped parks, gardens, viewpoints, and nature reserves rather than generic 'Nature focus' "
                "activities. Use mapped cafes/restaurants for meals; do not invent shop or restaurant names:\n"
                + json.dumps(place_facts, ensure_ascii=False)
            )
        return "\n".join(prompt_parts)

    @staticmethod
    def _ensure_unique_activity_stops(itinerary: AIItineraryResponse) -> None:
        seen_titles = set()
        seen_places = set()
        seen_meals: dict[str, set[str]] = {
            "breakfast": set(),
            "lunch": set(),
            "dinner": set(),
        }
        generic_phrases = (
            "orientation walk",
            "local food stop",
            "food focus",
            "interest focus",
            "casual local lunch",
            "causal local lunch",
            "coffee and pastry",
            "dinner near the main attraction",
            "local lunch",
        )
        generic_titles = {"adventure", "nature focus", "nature-based activity"}
        for day in itinerary.days:
            for activity in day.activities:
                title = " ".join(activity.title.casefold().split())
                if title in generic_titles or any(phrase in title for phrase in generic_phrases):
                    raise ValueError(f"Generic activity title is not destination-specific: {activity.title}")
                if title in seen_titles:
                    raise ValueError(f"Repeated activity title across itinerary: {activity.title}")
                seen_titles.add(title)

                if activity.location:
                    place_name = " ".join(activity.location.name.casefold().split())
                    if place_name in seen_places:
                        raise ValueError(f"Repeated venue across itinerary: {activity.location.name}")
                    seen_places.add(place_name)

            for meal_name in seen_meals:
                suggestion = getattr(day.meals, meal_name)
                normalized = " ".join((suggestion or "").casefold().split())
                if not normalized:
                    continue
                if any(phrase in normalized for phrase in generic_phrases):
                    raise ValueError(
                        f"Generic {meal_name} suggestion is not destination-specific"
                    )
                if normalized in seen_meals[meal_name]:
                    raise ValueError(f"Repeated {meal_name} suggestion across itinerary")
                seen_meals[meal_name].add(normalized)

    @staticmethod
    def _ensure_budget_fit(
        itinerary: AIItineraryResponse,
        budget: int,
        expected_days: int,
    ) -> None:
        if len(itinerary.days) != expected_days:
            raise ValueError(
                f"Expected {expected_days} itinerary days, received {len(itinerary.days)}"
            )
        daily_activity_limit = budget * 0.15 / expected_days
        for day in itinerary.days:
            activity_total = sum(activity.cost for activity in day.activities)
            if activity_total != day.estimated_cost:
                raise ValueError(
                    f"Day {day.day} estimated_cost must equal its activity fee sum"
                )
            if activity_total > daily_activity_limit:
                raise ValueError(
                    f"Day {day.day} activity fees exceed its suggested budget allocation"
                )

    @staticmethod
    def _ensure_mapped_activity_stops(
        itinerary: AIItineraryResponse,
        nearby_places: List[Dict[str, Any]],
    ) -> None:
        if not nearby_places:
            raise ValueError("No nearby map listings were available to verify activity locations")

        mapped_names = {
            " ".join(str(place.get("name") or "").casefold().split()): place
            for place in nearby_places
            if place.get("name") and place.get("lat") is not None and place.get("lon") is not None
        }
        used_places: set[str] = set()
        for day in itinerary.days:
            for activity in day.activities:
                names = [activity.title]
                if activity.location:
                    names.append(activity.location.name)
                match_key = next(
                    (
                        " ".join(name.casefold().split())
                        for name in names
                        if " ".join(name.casefold().split()) in mapped_names
                    ),
                    None,
                )
                if match_key is None:
                    raise ValueError(
                        f"Activity {activity.title!r} does not match an exact nearby mapped place"
                    )
                if match_key in used_places:
                    raise ValueError(
                        f"Mapped place {mapped_names[match_key]['name']!r} is repeated across activities"
                    )
                used_places.add(match_key)

    @staticmethod
    def _ensure_mapped_meals(itinerary: AIItineraryResponse) -> None:
        for day in itinerary.days:
            for meal in ("breakfast", "lunch", "dinner"):
                location = getattr(day.meals, f"{meal}_location")
                if location is None:
                    raise ValueError(
                        f"No exact mapped venue is available for Day {day.day} {meal}"
                    )

    @staticmethod
    def _mapped_location(place: Dict[str, Any]) -> AIActivityLocation:
        checked_at = place.get("checked_at")
        return AIActivityLocation(
            lat=float(place["lat"]),
            lng=float(place["lon"]),
            name=str(place["name"]),
            category=place.get("category"),
            address=place.get("address"),
            cuisine=place.get("cuisine"),
            opening_hours=place.get("opening_hours"),
            fee=place.get("fee"),
            charge=place.get("charge"),
            map_url=place.get("map_url"),
            source=place.get("source") or "OpenStreetMap",
            checked_at=checked_at.isoformat() if hasattr(checked_at, "isoformat") else checked_at,
        )

    @staticmethod
    def _estimate_activity_cost(place: Dict[str, Any], travelers: int) -> tuple[int, str]:
        fee = str(place.get("fee") or "").strip().casefold()
        if fee == "no":
            return 0, "OpenStreetMap lists no entry fee; confirm current venue rules."

        charge = str(place.get("charge") or "").strip()
        charge_match = re.search(r"\d[\d,]*(?:\.\d+)?", charge)
        if charge_match:
            listed_amount = min(float(charge_match.group().replace(",", "")), 20000)
            group_amount = round(listed_amount * travelers)
            return group_amount, f"Approximate group amount based on the listed charge ({charge}); verify with the venue."

        category = str(place.get("category") or "").casefold()
        per_person_estimate = 100
        if any(term in category for term in ("theme park", "water park")):
            per_person_estimate = 800
        elif "zoo" in category:
            per_person_estimate = 300
        elif any(term in category for term in ("museum", "gallery", "arts centre")):
            per_person_estimate = 150
        elif any(term in category for term in ("park", "place of worship")):
            per_person_estimate = 0
        elif "nature reserve" in category:
            per_person_estimate = 100
        elif "theatre" in category or "cinema" in category:
            per_person_estimate = 250
        return (
            per_person_estimate * travelers,
            f"Approximate category-based estimate for {travelers} traveler(s); verify the fee with the venue.",
        )

    @staticmethod
    def _attach_mapped_locations(
        itinerary: AIItineraryResponse,
        nearby_places: List[Dict[str, Any]],
        budget: int = 0,
        travelers: int = 1,
    ) -> None:
        mapped = {
            " ".join(str(place.get("name") or "").casefold().split()): place
            for place in nearby_places
            if place.get("name") and place.get("lat") is not None and place.get("lon") is not None
        }
        for day in itinerary.days:
            for activity in day.activities:
                names = [activity.title]
                if activity.location:
                    names.insert(0, activity.location.name)
                match = next(
                    (
                        mapped.get(" ".join(name.casefold().split()))
                        for name in names
                        if " ".join(name.casefold().split()) in mapped
                    ),
                    None,
                )
                if match:
                    activity.location = AIService._mapped_location(match)
                    activity.title = str(match["name"])
                    activity.cost, activity.cost_note = AIService._estimate_activity_cost(
                        match,
                        max(1, travelers),
                    )
                    activity.cost_is_estimate = True
                else:
                    activity.location = None
            day.location = next(
                (activity.location for activity in day.activities if activity.location),
                None,
            )

        food_places = [
            place for place in nearby_places
            if place.get("name")
            and place.get("lat") is not None
            and place.get("lon") is not None
            and any(
                category in str(place.get("category") or "").casefold()
                for category in ("restaurant", "cafe", "food", "market")
            )
        ]
        for day in itinerary.days:
            used_food_places: set[str] = set()
            for meal in ("breakfast", "lunch", "dinner"):
                location_field = f"{meal}_location"
                eligible_places = [
                    place for place in food_places
                    if " ".join(str(place["name"]).casefold().split()) not in used_food_places
                ]
                preferred_place = next(
                    (
                        place for place in eligible_places
                        if meal == "breakfast"
                        and "cafe" in str(place.get("category") or "").casefold()
                    ),
                    None,
                )
                if preferred_place is None:
                    preferred_place = next(
                        (
                            place for place in eligible_places
                            if meal != "breakfast"
                            and "restaurant" in str(place.get("category") or "").casefold()
                        ),
                        eligible_places[0] if eligible_places else None,
                    )

                if preferred_place is None:
                    setattr(
                        day.meals,
                        meal,
                        f"No exact {meal} venue was mapped for Day {day.day}; confirm a local option before travelling.",
                    )
                    setattr(day.meals, location_field, None)
                    continue

                place_name = str(preferred_place["name"])
                used_food_places.add(" ".join(place_name.casefold().split()))
                cuisine = preferred_place.get("cuisine")
                venue_type = preferred_place.get("category") or "food venue"
                meal_location = AIService._mapped_location(preferred_place)
                setattr(
                    day.meals,
                    meal,
                    f"{place_name} ({cuisine or venue_type}). Confirm it serves {meal} and check today's hours.",
                )
                setattr(day.meals, location_field, meal_location)

        daily_activity_budget = (
            max(0, round(budget * 0.15 / len(itinerary.days)))
            if budget > 0 and itinerary.days
            else None
        )
        for day in itinerary.days:
            if daily_activity_budget is not None:
                total = sum(activity.cost for activity in day.activities)
                if total > daily_activity_budget and total > 0:
                    scaled_costs = [
                        int(activity.cost * daily_activity_budget / total)
                        for activity in day.activities
                    ]
                    remaining = daily_activity_budget - sum(scaled_costs)
                    for index in range(len(scaled_costs)):
                        if remaining <= 0:
                            break
                        scaled_costs[index] += 1
                        remaining -= 1
                    for activity, scaled_cost in zip(day.activities, scaled_costs):
                        activity.cost = scaled_cost
                        if activity.cost_note:
                            activity.cost_note += " Adjusted to the activity budget."
            day.estimated_cost = sum(activity.cost for activity in day.activities)
    async def generate_itinerary(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        budget: int,
        interests: List[str],
        travelers: int,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> tuple[AIItineraryResponse, TokenUsage]:
        """Generate a full itinerary via OpenAI with structured JSON output.

        Validates the response against the Pydantic schema.
        Retries once with error-correction prompt if validation fails.
        
        Returns:
            Tuple of (AIItineraryResponse, TokenUsage)
        """
        if (
            self.provider == "openai" and not settings.OPENAI_API_KEY
        ) or (
            self.provider == "gemini" and not settings.GEMINI_API_KEY
        ):
            nearby_places = await self._fetch_nearby_places(destination)
            if nearby_places:
                itinerary, _ = await self.build_realistic_fallback_itinerary(
                    destination=destination,
                    start_date=start_date,
                    end_date=end_date,
                    budget=budget,
                    interests=interests,
                    travelers=travelers,
                    preferences=preferences,
                    nearby_places=nearby_places,
                )
            else:
                itinerary = self.build_fallback_itinerary(
                    destination=destination,
                    start_date=start_date,
                    end_date=end_date,
                    budget=budget,
                    interests=interests,
                    travelers=travelers,
                    preferences=preferences,
                )
            return itinerary, TokenUsage(input_tokens=0, output_tokens=0)

        nearby_places = await self._fetch_nearby_places(destination)
        user_prompt = self._build_generation_prompt(
            destination,
            start_date,
            end_date,
            budget,
            interests,
            travelers,
            preferences,
            nearby_places,
        )

        total_usage = TokenUsage(input_tokens=0, output_tokens=0)
        error_message = ""
        try:
            raw, usage = await self._call_llm_with_usage(
                system_prompt=ITINERARY_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.7,
                response_format={"type": "json_object"},
            )
            total_usage = usage or total_usage
            data = self._parse_json(raw)
            itinerary = AIItineraryResponse.model_validate(data)
            self._ensure_unique_activity_stops(itinerary)
            self._ensure_mapped_activity_stops(itinerary, nearby_places)
            self._attach_mapped_locations(
                itinerary,
                nearby_places,
                budget=budget,
                travelers=travelers,
            )
            self._ensure_mapped_meals(itinerary)
            self._ensure_budget_fit(itinerary, budget, (end_date - start_date).days + 1)
            return itinerary, total_usage
        except (ValidationError, json.JSONDecodeError, KeyError, RuntimeError, ValueError) as e:
            error_message = str(e)
            logger.warning(f"First AI attempt failed: {error_message}. Retrying with correction.")

        correction_prompt = f"""Your previous response had an error: {error_message[:200]}

Please fix the JSON and return ONLY valid JSON matching this exact structure:
{{
  "days": [
    {{
      "day": 1,
      "title": "Day title",
      "activities": [
        {{
          "id": "activity-1-0",
          "time": "09:00",
          "title": "Activity name",
          "description": "Description",
          "type": "sightseeing",
          "cost": 25,
          "location": {{"lat": 0.0, "lng": 0.0, "name": "Location"}},
          "duration": "2 hours"
        }}
      ],
      "estimated_cost": 100,
      "meals": {{"breakfast": "...", "lunch": "...", "dinner": "..."}},
      "location": {{"lat": 0.0, "lng": 0.0, "name": "Destination"}}
    }}
  ]
}}

Original request: {user_prompt}"""

        try:
            raw, usage = await self._call_llm_with_usage(
                system_prompt=ITINERARY_SYSTEM_PROMPT,
                user_prompt=correction_prompt,
                temperature=0.5,
                response_format={"type": "json_object"},
            )
            total_usage.input_tokens += usage.input_tokens if usage else 0
            total_usage.output_tokens += usage.output_tokens if usage else 0
            total_usage.total_tokens = total_usage.input_tokens + total_usage.output_tokens
            data = self._parse_json(raw)
            itinerary = AIItineraryResponse.model_validate(data)
            self._ensure_unique_activity_stops(itinerary)
            self._ensure_mapped_activity_stops(itinerary, nearby_places)
            self._attach_mapped_locations(
                itinerary,
                nearby_places,
                budget=budget,
                travelers=travelers,
            )
            self._ensure_mapped_meals(itinerary)
            self._ensure_budget_fit(itinerary, budget, (end_date - start_date).days + 1)
            return itinerary, total_usage
        except (ValidationError, json.JSONDecodeError, RuntimeError, ValueError) as e2:
            logger.warning(f"AI retry also failed: {e2}. Using deterministic fallback itinerary.")
            fallback, _ = await self.build_realistic_fallback_itinerary(
                destination=destination,
                start_date=start_date,
                end_date=end_date,
                budget=budget,
                interests=interests,
                travelers=travelers,
                preferences=preferences,
                nearby_places=nearby_places,
            )
            return (
                fallback,
                TokenUsage(input_tokens=0, output_tokens=0),
            )

    # ── Refinement ───────────────────────────────────────────────────

    async def refine_itinerary(
        self,
        current_itinerary: List[AIItineraryDay],
        user_message: str,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> AIRefinementResponse:
        """Refine specific days of an itinerary based on user instruction.

        Sends existing itinerary as context + user instruction.
        Returns only the modified day(s).
        """
        # Serialize current itinerary
        itinerary_json = json.dumps(
            [day.model_dump() for day in current_itinerary],
            indent=2,
            default=str,
        )

        pref_str = ""
        if preferences:
            pref_str = f"\nUser preferences: {json.dumps(preferences, default=str)}"

        user_prompt = f"""Current itinerary:
{itinerary_json}

User instruction: {user_message}{pref_str}

Modify only the affected day(s) and return them."""

        try:
            raw = await self._call_llm(
                system_prompt=REFINEMENT_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.6,
                response_format={"type": "json_object"},
            )
            data = self._parse_json(raw)
            return AIRefinementResponse.model_validate(data)
        except (ValidationError, json.JSONDecodeError) as e:
            logger.warning(f"Refinement validation failed: {e}. Retrying.")
            # Retry with more explicit correction
            retry_prompt = f"""Your previous response was invalid. Please return ONLY valid JSON with this exact structure:
{{
  "modified_days": [ /* modified day objects */ ],
  "summary": "What changed"
}}

User instruction: {user_message}"""
            raw = await self._call_llm(
                system_prompt=REFINEMENT_SYSTEM_PROMPT,
                user_prompt=retry_prompt,
                temperature=0.4,
                response_format={"type": "json_object"},
            )
            data = self._parse_json(raw)
            return AIRefinementResponse.model_validate(data)

    # ── Variants ─────────────────────────────────────────────────────

    async def generate_variants(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        budget: int,
        interests: List[str],
        travelers: int,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> AIVariantsResponse:
        """Generate 3 budget-tier variants concurrently.

        Uses asyncio.gather for parallel API calls.
        """
        import asyncio

        tiers = [
            ("Budget", int(budget * 0.5)),
            ("Mid-Range", budget),
            ("Luxury", int(budget * 1.8)),
        ]

        async def _generate_single_variant(
            tier_name: str, tier_budget: int
        ) -> AIVariantResponse:
            num_days = (end_date - start_date).days + 1

            pref_str = ""
            if preferences:
                pref_str = f"\nPreferences: {json.dumps(preferences, default=str)}"

            currency_code = currency_code_for_destination(destination)
            symbol = currency_symbol(currency_code)
            user_prompt = f"""Create a {tier_name}-tier {num_days}-day itinerary for {destination}.
Destination currency: {currency_code}. Budget: {symbol}{tier_budget} for {travelers} traveler(s)
Interests: {', '.join(interests)}
Dates: {start_date} to {end_date}{pref_str}

This is the {tier_name} variant. Adjust accommodations, dining, and activities accordingly."""

            raw = await self._call_llm(
                system_prompt=VARIANT_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.7,
                response_format={"type": "json_object"},
            )
            data = self._parse_json(raw)

            # Wrap single variant in the expected structure if needed
            if "variants" in data:
                # The AI returned all variants — extract ours
                for v in data["variants"]:
                    if v.get("tier_name") == tier_name:
                        return AIVariantResponse.model_validate(v)

            # Direct variant response
            if "tier_name" not in data:
                data["tier_name"] = tier_name
            if "total_cost_estimate" not in data:
                data["total_cost_estimate"] = tier_budget

            return AIVariantResponse.model_validate(data)

        # Run all 3 concurrently
        results = await asyncio.gather(
            *[_generate_single_variant(name, b) for name, b in tiers],
            return_exceptions=True,
        )

        variants: List[AIVariantResponse] = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Variant {tiers[i][0]} failed: {result}")
                # Provide a fallback variant
                variants.append(
                    AIVariantResponse(
                        tier_name=tiers[i][0],
                        total_cost_estimate=tiers[i][1],
                        highlights=[f"{tiers[i][0]} travel experience"],
                        days=[],  # Empty — frontend should handle gracefully
                    )
                )
            else:
                variants.append(result)

        return AIVariantsResponse(variants=variants)
