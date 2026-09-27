"""Service to select a surprise destination based on inputs.

Attempts to use the configured AI provider when available; otherwise falls
back to a small heuristic list so the feature works in tests and offline.
"""
from __future__ import annotations

from typing import List, Dict
import random

from app.services.ai_service import AIService


_SUGGESTIONS: Dict[str, List[str]] = {
    "culture": ["Lisbon, Portugal", "Kyoto, Japan", "Seville, Spain"],
    "food": ["Lyon, France", "Bologna, Italy", "Istanbul, Turkey"],
    "beach": ["Tulum, Mexico", "Bali, Indonesia", "Nice, France"],
    "adventure": ["Queenstown, New Zealand", "Reykjavik, Iceland", "Cusco, Peru"],
    "default": ["Prague, Czechia", "Barcelona, Spain", "Porto, Portugal"],
}


async def pick_surprise_destination(budget: int | None = None, start_date: str | None = None, end_date: str | None = None, interests: List[str] | None = None) -> Dict:
    """Return a dict with `destination` and `reason`.

    Prefers AI suggestion when available; otherwise uses a heuristic.
    """
    ai = AIService()
    # If AI is configured, attempt a short prompt (best-effort).
    if ai.openai_client:
        try:
            system = "You are a travel concierge. Suggest a single surprising destination (city, country) in JSON: {\"destination\": \"City, Country\", \"reason\": \"short reason\"}."
            interests_text = ",".join(interests) if interests else "general"
            user = f"Budget: {budget or 'any'}. Dates: {start_date or 'any'} to {end_date or 'any'}. Interests: {interests_text}. Return only JSON."
            content = await ai._call_llm(system, user, temperature=0.8, max_tokens=200)
            import json

            data = json.loads(content)
            if isinstance(data, dict) and data.get("destination"):
                return {"destination": data.get("destination"), "reason": data.get("reason", "")}
        except Exception:
            # If AI fails, fall back to heuristic
            pass

    # Heuristic fallback: pick from interest buckets
    picks: List[str] = []
    if interests:
        for it in interests:
            picks.extend(_SUGGESTIONS.get(it, []))
    if not picks:
        picks = _SUGGESTIONS["default"]

    dest = random.choice(picks)
    reason = f"Matches interests {', '.join(interests)}" if interests else "A delightful surprise"
    return {"destination": dest, "reason": reason}
