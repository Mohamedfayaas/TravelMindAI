"""AI service: structured prompt building + OpenAI API calls + validation."""
from __future__ import annotations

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
5. Costs should be realistic estimates in INR
6. Spread activities logically across the day (9:00 to 21:00)
7. Include the destination's most popular attractions AND hidden gems
8. Consider walking/transit time between locations
9. Make descriptions engaging and specific (not generic)

OUTPUT FORMAT: Return a JSON object with a "days" array. Each day must have:
- day (int): Day number
- title (str): Themed title
- activities (array): Each with id, time, title, description, type, cost, location {lat, lng, name}, duration
- estimated_cost (int): Daily total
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

    def _build_fallback_itinerary(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        budget: int,
        interests: List[str],
        travelers: int,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> AIItineraryResponse:
        """Create a deterministic itinerary when the AI provider is unavailable."""
        num_days = max(1, (end_date - start_date).days + 1)
        interest_text = ", ".join(interests[:3]) if interests else "local highlights"
        base_daily_budget = max(100, budget // max(1, num_days))
        destination_name = destination or "your destination"

        days: list[AIItineraryDay] = []
        for day_index in range(1, num_days + 1):
            activity_specs = [
                {
                    "time": "09:00",
                    "title": "Orientation walk",
                    "description": f"Start the day with a relaxed overview of {destination_name} and its most iconic streets.",
                    "type": "sightseeing",
                    "cost": max(15, base_daily_budget // 8),
                },
                {
                    "time": "13:00",
                    "title": "Local food stop",
                    "description": "Enjoy a well-reviewed local restaurant or market experience that suits the trip style.",
                    "type": "food",
                    "cost": max(20, base_daily_budget // 6),
                },
                {
                    "time": "17:00",
                    "title": f"{interest_text.title()} focus",
                    "description": f"Spend the afternoon exploring the interests that matter most to this journey: {interest_text}.",
                    "type": "culture" if "culture" in interest_text.lower() else "relaxation",
                    "cost": max(25, base_daily_budget // 5),
                },
            ]
            activities = [
                {
                    "id": f"activity-{day_index}-{idx}",
                    "time": spec["time"],
                    "title": spec["title"],
                    "description": spec["description"],
                    "type": spec["type"],
                    "cost": spec["cost"],
                    "location": {"lat": 0.0, "lng": 0.0, "name": destination_name},
                    "duration": "2 hours",
                }
                for idx, spec in enumerate(activity_specs)
            ]
            days.append(
                AIItineraryDay(
                    day=day_index,
                    title=f"Day {day_index}: {destination_name}",
                    activities=activities,
                    estimated_cost=sum(activity["cost"] for activity in activities),
                    meals={
                        "breakfast": "Coffee and pastry",
                        "lunch": "Casual local lunch",
                        "dinner": "Dinner near the main attractions",
                    },
                    location={"lat": 0.0, "lng": 0.0, "name": destination_name},
                )
            )

        return AIItineraryResponse(days=days)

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

        prompt_parts.append("\nGenerate a complete day-by-day itinerary with engaging activities.")
        return "\n".join(prompt_parts)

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
            return AIItineraryResponse.model_validate(data), total_usage
        except (ValidationError, json.JSONDecodeError, KeyError, RuntimeError) as e:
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
            return AIItineraryResponse.model_validate(data), total_usage
        except (ValidationError, json.JSONDecodeError, RuntimeError) as e2:
            logger.warning(f"AI retry also failed: {e2}. Using deterministic fallback itinerary.")
            return (
                self._build_fallback_itinerary(
                    destination=destination,
                    start_date=start_date,
                    end_date=end_date,
                    budget=budget,
                    interests=interests,
                    travelers=travelers,
                    preferences=preferences,
                ),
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
