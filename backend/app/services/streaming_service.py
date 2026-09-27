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
from app.schemas.ai import AIItineraryDay, AIItineraryResponse

logger = logging.getLogger(__name__)

# ── System Prompt (same as in ai_service) ───────────────────────────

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
        user_prompt = self._build_generation_prompt(
            destination, start_date, end_date, budget, interests, travelers, preferences
        )

        messages = [
            {"role": "system", "content": ITINERARY_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        try:
            if self.provider == "openai":
                if not settings.OPENAI_API_KEY:
                    raise RuntimeError("OpenAI API key is not configured")

                completion: ChatCompletion = await self.openai_client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=4000,
                    response_format={"type": "json_object"},
                )
                content = completion.choices[0].message.content
                usage = completion.usage if completion.usage else None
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
            except Exception as e:
                yield {
                    "type": "error",
                    "error": f"Validation failed: {str(e)[:200]}",
                }
                return

            for i, day in enumerate(full_response.days, start=1):
                yield {
                    "type": "day",
                    "day_number": i,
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
