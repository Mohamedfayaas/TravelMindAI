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


async def pick_surprise_destination(
    budget: int | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    interests: List[str] | None = None,
    preferences: Dict | None = None,
) -> Dict:
    """Return a dict with `destination` and `reason`.

    Prefers AI suggestion when available; otherwise uses a heuristic.
    """
    ai = AIService()
    # If AI is configured, attempt a short prompt (best-effort).
    if ai.openai_client:
        try:
            system = "You are a travel concierge. Suggest a single surprising destination (city, country) in JSON: {\"destination\": \"City, Country\", \"reason\": \"short reason\"}."
            interests_text = ", ".join(interests) if interests else "general"
            profile_text = ""
            if preferences:
                profile_items = []
                if preferences.get("travel_style"):
                    profile_items.append(f"{preferences['travel_style']} travel style")
                if preferences.get("preferred_pace"):
                    profile_items.append(f"{preferences['preferred_pace']} pace")
                profile_items.extend(
                    str(item).replace("_", " ")
                    for item in preferences.get("experience_preferences", [])
                )
                profile_items.extend(
                    str(item).replace("_", " ")
                    for item in preferences.get("accessibility_needs", [])
                )
                if preferences.get("preferred_transport"):
                    profile_items.append(
                        f"{str(preferences['preferred_transport']).replace('_', ' ')} transport"
                    )
                if preferences.get("sustainability_priority"):
                    profile_items.append("sustainability priority")
                profile_text = f" Saved travel profile: {', '.join(profile_items)}."
            user = (
                f"Budget: {budget or 'any'}. Dates: {start_date or 'any'} to {end_date or 'any'}. "
                f"Interests: {interests_text}.{profile_text} Choose a destination that fits the "
                "interests and saved profile; don't claim an accessibility feature is verified "
                "without checking it. Return only JSON."
            )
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
    category_tokens = [str(interest).casefold() for interest in interests or []]
    if preferences:
        category_tokens.extend(
            str(preference).casefold().replace("_", " ")
            for preference in preferences.get("experience_preferences", [])
        )

    matched_categories = set()
    for token in category_tokens:
        if any(term in token for term in ("food", "cuisine", "culinary", "market")):
            matched_categories.add("food")
        elif any(term in token for term in ("beach", "island", "coast", "water")):
            matched_categories.add("beach")
        elif any(term in token for term in ("adventure", "nature", "wildlife", "outdoor")):
            matched_categories.add("adventure")
        elif any(term in token for term in ("culture", "history", "heritage", "architecture", "night")):
            matched_categories.add("culture")
    for category in matched_categories:
        picks.extend(_SUGGESTIONS[category])
    if not picks:
        picks = _SUGGESTIONS["default"]

    dest = random.choice(picks)
    reason_parts = []
    if interests:
        reason_parts.append(f"interests {', '.join(interests)}")
    if preferences and preferences.get("experience_preferences"):
        reason_parts.append(
            f"travel profile {', '.join(str(item).replace('_', ' ') for item in preferences['experience_preferences'])}"
        )
    reason = f"Matches {' and '.join(reason_parts)}" if reason_parts else "A delightful surprise"
    return {"destination": dest, "reason": reason}
