"""AI service: structured prompt building + OpenAI API calls + validation."""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

import httpx
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion
from pydantic import ValidationError

from app.core.config import settings
from app.schemas.ai import (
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

# ── System Prompt ───────────────────────────────────────────────────

ITINERARY_SYSTEM_PROMPT = """You are an expert travel planner AI. Your task is to create detailed, personalized day-by-day travel itineraries.

RULES:
1. Return ONLY valid JSON matching the exact schema provided
2. Every day must have 3-6 activities with realistic times (HH:MM format)
3. Activities should be diverse and match the user's interests
4. Include meal suggestions for each day
5. Activity costs should be realistic INR fees for the whole traveler group; set food activities to zero when they are ordinary meals
6. Spread activities logically across the day (9:00 to 21:00)
7. Include the destination's most popular attractions AND hidden gems
8. Consider walking/transit time between locations
9. Make descriptions engaging and specific (not generic)
10. Use distinct named places and activities across the whole trip; never repeat a venue, activity title, or generic placeholder on another day
11. Keep each day's stops geographically compact, allow realistic meal and transit breaks, and do not invent opening hours, entry fees, or coordinates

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
        interest_words = {interest.casefold() for interest in interests}

        def place_activity_type(category: str) -> str:
            category_lower = category.casefold()
            if any(word in category_lower for word in ("restaurant", "cafe", "food", "street")):
                return "food"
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

        place_pool = list(unique_places)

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
                ("Heritage quarter and architecture", "Choose a compact heritage area and explore at a comfortable pace."),
                ("Museum or local history visit", "Pick a well-reviewed museum or cultural collection and allow time for a relaxed visit."),
                ("Landmark and surrounding streets", "Visit a major public landmark and explore nearby streets without rushing."),
                ("Local arts and craft district", "Look for a local gallery or artisan area and check visitor access before setting out."),
                ("Historic buildings circuit", "Choose a short, walkable route between notable public buildings."),
            ],
            "food": [
                ("Regional lunch experience", "Choose a well-reviewed local restaurant and try a regional specialty."),
                ("Market and local flavours", "Browse a public market and select food stalls with current operating hours."),
                ("Neighbourhood cafe break", "Take a relaxed meal break at a cafe close to the day's route."),
                ("Traditional set-meal lunch", "Look for a local set meal or thali option that fits dietary needs."),
                ("Local snacks and tasting stop", "Try a few regional snacks from established vendors rather than rushing between stops."),
            ],
            "afternoon": [
                ("Garden pause before sunset", "Choose a public garden or green space for a shaded break before evening."),
                ("Scenic viewpoint or waterfront", "Check local access and weather, then plan a short visit to a nearby viewpoint or waterfront."),
                ("Gallery and relaxed shopping", "Combine a small gallery visit with browsing a nearby shopping street."),
                ("Evening cultural experience", "Check local listings for a performance or community event before making plans."),
                ("Easy nature trail", "Choose a short, accessible trail or park loop and allow time to return before dark."),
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

        days: list[AIItineraryDay] = []
        used_activity_titles = set()
        for day_index in range(1, num_days + 1):
            times = time_patterns[(day_index - 1) % len(time_patterns)]
            slots = [
                ("morning", times[0], "2 hours", morning_preferences),
                ("food", times[1], "1.5 hours", ["food"]),
                ("afternoon", times[2], "1.5 hours", afternoon_preferences),
            ]
            activities = []
            for slot_index, (slot_name, activity_time, duration, preferred_types) in enumerate(slots):
                place = select_place(preferred_types)
                if place:
                    title = place["name"]
                    category = str(place.get("category") or "local attraction")
                    activity_type = place_activity_type(category)
                    description = (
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
                        "food" if slot_name == "food"
                        else "relaxation" if slot_name == "afternoon" and "nature" in interest_words
                        else "sightseeing" if slot_name == "morning"
                        else "culture"
                    )
                    description = f"{description} Check local access and travel time for {destination_name}."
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
                    meals=meal_suggestions[(day_index - 1) % len(meal_suggestions)],
                    location=first_location,
                )
            )

        return AIItineraryResponse(days=days)

    async def build_realistic_fallback_itinerary(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        budget: int,
        interests: List[str],
        travelers: int,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> tuple[AIItineraryResponse, bool]:
        """Add mapped OpenStreetMap places to the fallback plan when lookup succeeds."""
        nearby_places: List[Dict[str, Any]] = []
        try:
            nearby_places = await asyncio.wait_for(
                get_nearby_activities(destination),
                timeout=12,
            )
        except (asyncio.TimeoutError, httpx.HTTPError, RuntimeError, ValueError) as exc:
            logger.warning("Nearby place lookup failed for fallback itinerary: %s", exc)

        return (
            self.build_fallback_itinerary(
                destination=destination,
                start_date=start_date,
                end_date=end_date,
                budget=budget,
                interests=interests,
                travelers=travelers,
                preferences=preferences,
                nearby_places=nearby_places,
            ),
            bool(nearby_places),
        )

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
    ) -> str:
        """Build the user prompt for itinerary generation."""
        num_days = (end_date - start_date).days + 1

        prompt_parts = [
            f"Create a {num_days}-day itinerary for {destination}.",
            f"Dates: {start_date} to {end_date}",
            f"Budget: ₹{budget} total for {travelers} traveler(s)",
            f"Interests: {', '.join(interests)}",
            f"Number of days: {num_days}",
        ]

        if preferences:
            if preferences.get("travel_style"):
                prompt_parts.append(f"Travel style: {preferences['travel_style']}")
            if preferences.get("preferred_pace"):
                prompt_parts.append(f"Preferred pace: {preferences['preferred_pace']}")
            if preferences.get("dietary_restrictions"):
                restrictions = preferences["dietary_restrictions"]
                if restrictions:
                    prompt_parts.append(f"Dietary restrictions: {', '.join(restrictions)}")

        prompt_parts.append(
            "\nGenerate a complete day-by-day itinerary with named, destination-specific places. "
            "Do not repeat an activity title or venue on another day; avoid generic placeholders "
            "such as 'orientation walk', 'local food stop', or 'interest focus'. Keep each day's "
            "route geographically compact and include realistic meal, rest, and transit breaks. "
            "Do not invent opening hours, entry fees, or uncertain coordinates."
        )
        return "\n".join(prompt_parts)

    @staticmethod
    def _ensure_unique_activity_stops(itinerary: AIItineraryResponse) -> None:
        seen_titles = set()
        seen_places = set()
        for day in itinerary.days:
            for activity in day.activities:
                title = " ".join(activity.title.casefold().split())
                if title in seen_titles:
                    raise ValueError(f"Repeated activity title across itinerary: {activity.title}")
                seen_titles.add(title)

                if activity.location:
                    place_name = " ".join(activity.location.name.casefold().split())
                    if place_name in seen_places:
                        raise ValueError(f"Repeated venue across itinerary: {activity.location.name}")
                    seen_places.add(place_name)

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
        user_prompt = self._build_generation_prompt(
            destination, start_date, end_date, budget, interests, travelers, preferences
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

            user_prompt = f"""Create a {tier_name}-tier {num_days}-day itinerary for {destination}.
Budget: ₹{tier_budget} for {travelers} traveler(s)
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
