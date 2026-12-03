"""Streaming service for real-time itinerary generation via WebSocket.

Chunks the AI response by day and sends JSON objects incrementally to clients.
"""
from __future__ import annotations

import json
import logging
from typing import AsyncGenerator, Optional, Dict, Any, List
from datetime import date

import httpx
from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion

from app.core.config import settings
from app.schemas.ai import AIItineraryResponse
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)


class TokenUsage:
    def __init__(self, input_tokens: int, output_tokens: int):
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.total_tokens = input_tokens + output_tokens

# ── System Prompt (same as in ai_service) ───────────────────────────

ITINERARY_SYSTEM_PROMPT = """You are an expert travel planner AI. Your task is to create detailed, personalized day-by-day travel itineraries.

RULES:
1. Return ONLY valid JSON matching the exact schema provided
2. Plan 2-6 activities per day with realistic times (HH:MM format); follow the user's preferred pace and reduce the daily load for accessibility needs
3. Activities should be diverse and match the user's interests
4. Include meal suggestions for each day
5. Treat the budget as the total for the whole traveler group and plan within the suggested allocation in the user request
6. Costs should be realistic estimates in the destination's local currency; do not mark unknown fees as free
7. Spread activities logically across the day (9:00 to 21:00) with time for meals, rest, and travel
8. Use real named places for this destination; prefer supplied OpenStreetMap places when available
9. Include varied activities and specific meal suggestions that fit the destination
10. Use distinct named places and activities across the whole trip; never repeat a venue, title, or generic placeholder on another day
11. Keep each day's stops geographically compact and do not invent opening hours, entry fees, or coordinates

OUTPUT FORMAT: Return a JSON object with a "days" array. Each day must have:
- day (int): Day number
- title (str): Themed title
- activities (array): Each with id, time, title, description, type, cost, location {lat, lng, name}, duration
- estimated_cost (int): Daily total
- meals {breakfast, lunch, dinner}: Meal suggestions
- location {lat, lng, name}: Primary location

ACTIVITY TYPES (use exactly these): sightseeing, food, adventure, relaxation, culture, shopping, nightlife, transit

IMPORTANT: Return ONLY the JSON. No markdown, no explanation, no code blocks."""


class StreamingItineraryService:
    """Service for streaming itinerary generation to WebSocket clients."""

    def __init__(self):
        self.provider = settings.AI_PROVIDER.lower()
        self.model = settings.OPENAI_MODEL if self.provider == "openai" else settings.GEMINI_MODEL
        self.openai_client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_API_BASE_URL,
        ) if self.provider == "openai" and settings.OPENAI_API_KEY else None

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
        return AIService()._build_generation_prompt(
            destination,
            start_date,
            end_date,
            budget,
            interests,
            travelers,
            preferences,
            nearby_places,
        )

    async def stream_itinerary_generation(
        self,
        destination: str,
        start_date: date,
        end_date: date,
        budget: int,
        interests: List[str],
        travelers: int,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream itinerary generation results to WebSocket client.

        Yields JSON objects for each day as they're generated, plus metadata.

        Yields:
            Dict with structure:
            - type: "day" | "complete" | "error"
            - day (if type="day"): AIItineraryDay data
            - day_number (if type="day"): which day (1-indexed)
            - summary (if type="complete"): generation summary
            - error (if type="error"): error message
        """
        ai_service = AIService()
        nearby_places = await ai_service._fetch_nearby_places(destination)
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

        missing_provider_key = (
            self.provider == "openai" and not settings.OPENAI_API_KEY
        ) or (
            self.provider == "gemini" and not settings.GEMINI_API_KEY
        )
        if missing_provider_key:
            if nearby_places:
                try:
                    fallback, used_mapped_places = await ai_service.build_realistic_fallback_itinerary(
                        destination=destination,
                        start_date=start_date,
                        end_date=end_date,
                        budget=budget,
                        interests=interests,
                        travelers=travelers,
                        preferences=preferences,
                        nearby_places=nearby_places,
                    )
                except ValueError:
                    fallback = ai_service.build_fallback_itinerary(
                        destination=destination,
                        start_date=start_date,
                        end_date=end_date,
                        budget=budget,
                        interests=interests,
                        travelers=travelers,
                        preferences=preferences,
                        nearby_places=nearby_places,
                    )
                    used_mapped_places = True
            else:
                fallback = ai_service.build_fallback_itinerary(
                    destination=destination,
                    start_date=start_date,
                    end_date=end_date,
                    budget=budget,
                    interests=interests,
                    travelers=travelers,
                    preferences=preferences,
                )
                used_mapped_places = False
            for index, day in enumerate(fallback.days, start=1):
                yield {
                    "type": "day",
                    "day_number": index,
                    "day": day.model_dump(),
                }
            yield {
                "type": "complete",
                "summary": f"Created a basic {len(fallback.days)}-day itinerary",
                "tokens_used": None,
                "input_tokens": None,
                "output_tokens": None,
                "fallback": True,
                "fallback_notice": (
                    "AI is unavailable. The starter plan uses available nearby OpenStreetMap "
                    "listings alongside general ideas; confirm venues, hours, fees, and routes "
                    "before visiting."
                    if used_mapped_places
                    else "AI is unavailable and nearby mapped places could not be loaded. "
                    "This varied starter plan uses general ideas, not verified venue listings; "
                    "check local maps, hours, and fees before visiting."
                ),
            }
            return

        messages = [
            {"role": "system", "content": ITINERARY_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        try:
            if self.provider == "openai":
                if not settings.OPENAI_API_KEY:
                    raise RuntimeError("OpenAI API key is not configured")

                stream = await self.openai_client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=4000,
                    response_format={"type": "json_object"},
                    stream=True,
                    stream_options={"include_usage": True},
                )
                content = ""
                usage = None

                async for chunk in stream:
                    if chunk.usage:
                        usage = TokenUsage(
                            input_tokens=chunk.usage.prompt_tokens or 0,
                            output_tokens=chunk.usage.completion_tokens or 0,
                        )

                    if not chunk.choices:
                        continue

                    delta = chunk.choices[0].delta.content
                    if not delta:
                        continue

                    content += delta
            elif self.provider == "gemini":
                if not settings.GEMINI_API_KEY:
                    raise RuntimeError("Gemini API key is not configured")

                url = f"{settings.GEMINI_API_URL}/{self.model}:generate"
                body = {
                    "prompt": {"text": f"{ITINERARY_SYSTEM_PROMPT}\n\n{user_prompt}".strip()},
                    "temperature": 0.7,
                    "maxOutputTokens": 4000,
                }
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        url,
                        params={"key": settings.GEMINI_API_KEY},
                        json=body,
                        headers={"Content-Type": "application/json"},
                    )
                    response.raise_for_status()
                    result = response.json()
                candidates = result.get("candidates") or []
                if not candidates:
                    yield {"type": "error", "error": "Gemini returned no candidates"}
                    return
                content = candidates[0].get("output")
                usage_metadata = result.get("metadata", {})
                usage = TokenUsage(
                    input_tokens=usage_metadata.get("requestTokenCount", 0) or 0,
                    output_tokens=usage_metadata.get("responseTokenCount", 0) or 0,
                )
            else:
                raise RuntimeError(f"Unsupported AI provider: {self.provider}")

            if not content:
                yield {
                    "type": "error",
                    "error": "Empty response from AI",
                }
                return

            try:
                data = json.loads(content)
            except json.JSONDecodeError as e:
                yield {
                    "type": "error",
                    "error": f"Invalid JSON from AI: {str(e)}",
                }
                return

            try:
                full_response = AIItineraryResponse.model_validate(data)
                ai_service._ensure_unique_activity_stops(full_response)
                ai_service._ensure_mapped_activity_stops(full_response, nearby_places)
                ai_service._attach_mapped_locations(
                    full_response,
                    nearby_places,
                    budget=budget,
                    travelers=travelers,
                )
                ai_service._ensure_mapped_meals(full_response)
                ai_service._ensure_budget_fit(
                    full_response,
                    budget,
                    (end_date - start_date).days + 1,
                )
            except Exception as exc:
                logger.warning("Streaming AI output was not realistic enough: %s", exc)
                try:
                    fallback, used_mapped_places = await ai_service.build_realistic_fallback_itinerary(
                        destination=destination,
                        start_date=start_date,
                        end_date=end_date,
                        budget=budget,
                        interests=interests,
                        travelers=travelers,
                        preferences=preferences,
                        nearby_places=nearby_places,
                    )
                except ValueError as fallback_error:
                    yield {
                        "type": "error",
                        "error": str(fallback_error),
                    }
                    return
                for index, day in enumerate(fallback.days, start=1):
                    yield {
                        "type": "day",
                        "day_number": index,
                        "day": day.model_dump(),
                    }
                yield {
                    "type": "complete",
                    "summary": f"Created a grounded {len(fallback.days)}-day itinerary",
                    "tokens_used": usage.total_tokens if usage else None,
                    "input_tokens": usage.input_tokens if usage else None,
                    "output_tokens": usage.output_tokens if usage else None,
                    "fallback": True,
                    "fallback_notice": (
                        "The AI plan repeated generic activities or exceeded the activity budget. "
                        "This itinerary uses distinct nearby OpenStreetMap places; confirm venue hours, fees, and travel times."
                        if used_mapped_places
                        else "The AI plan did not meet the itinerary quality or budget checks. "
                        "This starter plan uses general ideas because mapped venues were unavailable."
                    ),
                }
                return

            for index, day in enumerate(full_response.days, start=1):
                yield {
                    "type": "day",
                    "day_number": index,
                    "day": day.model_dump(),
                }

            yield {
                "type": "complete",
                "summary": f"Generated {len(full_response.days)} days",
                "tokens_used": usage.total_tokens if usage else None,
                "input_tokens": usage.input_tokens if usage else None,
                "output_tokens": usage.output_tokens if usage else None,
            }

        except Exception as e:
            logger.error(f"Streaming generation failed: {e}")
            yield {
                "type": "error",
                "error": f"Generation failed: {str(e)}",
            }
