"""Find real nearby attractions and activities from OpenStreetMap data."""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

import httpx

from app.services.maps_service import geocode

_OVERPASS_ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.nchc.org.tw/api/interpreter",
)


def _distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    earth_radius_meters = 6_371_000
    lat1_rad, lat2_rad = math.radians(lat1), math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    return round(earth_radius_meters * 2 * math.atan2(math.sqrt(haversine), math.sqrt(1 - haversine)))


def _activity_category(tags: dict[str, Any]) -> str:
    tourism = tags.get("tourism")
    if tourism:
        return {
            "attraction": "Tourist attraction",
            "museum": "Museum",
            "gallery": "Art gallery",
            "zoo": "Zoo",
            "theme_park": "Theme park",
        }.get(tourism, "Tourist attraction")

    leisure = tags.get("leisure")
    if leisure:
        return {
            "park": "Park",
            "nature_reserve": "Nature reserve",
            "water_park": "Water park",
            "sports_centre": "Sports centre",
            "stadium": "Stadium",
        }.get(leisure, "Outdoor activity")

    amenity = tags.get("amenity")
    if amenity == "restaurant":
        return "Restaurant"
    if amenity == "cafe":
        return "Cafe"
    if amenity == "fast_food":
        return "Street food"
    if amenity == "food_court":
        return "Food court"
    if amenity == "marketplace":
        return "Local market"
    if amenity == "place_of_worship":
        return "Place of worship"
    if amenity == "theatre":
        return "Theatre"
    if amenity == "cinema":
        return "Cinema"
    if amenity == "arts_centre":
        return "Arts centre"

    return "Historic site"


async def get_nearby_activities(destination: str, radius_meters: int = 8000) -> list[dict[str, Any]]:
    """Return named, mapped places near a destination; never fabricate event schedules."""
    location = await geocode(destination)
    center = location.get("normalized") or {}
    latitude = center.get("lat")
    longitude = center.get("lon")
    if latitude is None or longitude is None:
        raise ValueError(f"Could not locate destination: {destination}")

    latitude = float(latitude)
    longitude = float(longitude)
    query = f"""[out:json][timeout:18];
(
  nwr(around:{radius_meters},{latitude},{longitude})[tourism~"^(attraction|museum|gallery|zoo|theme_park)$"];
  nwr(around:{radius_meters},{latitude},{longitude})[historic];
  nwr(around:{radius_meters},{latitude},{longitude})[leisure~"^(park|nature_reserve|water_park|sports_centre|stadium)$"];
  nwr(around:{radius_meters},{latitude},{longitude})[amenity~"^(place_of_worship|arts_centre|theatre|cinema|restaurant|cafe|fast_food|food_court|marketplace)$"];
);
out center tags;"""

    last_error: Exception | None = None
    for endpoint in _OVERPASS_ENDPOINTS:
        try:
            async with httpx.AsyncClient(timeout=22.0) as client:
                response = await client.post(
                    endpoint,
                    data={"data": query},
                    headers={"User-Agent": "TravelMind/1.0 (local activity lookup)"},
                )
                response.raise_for_status()
            elements = response.json().get("elements", [])
            activities = []
            seen_names = set()
            checked_at = datetime.now(timezone.utc)

            for element in elements:
                tags = element.get("tags") or {}
                name = (tags.get("name") or "").strip()
                if not name or name.casefold() in seen_names:
                    continue

                coordinates = element.get("center") or element
                lat, lon = coordinates.get("lat"), coordinates.get("lon")
                if lat is None or lon is None:
                    continue

                seen_names.add(name.casefold())
                activities.append(
                    {
                        "id": f"{element.get('type')}/{element.get('id')}",
                        "name": name,
                        "category": _activity_category(tags),
                        "address": tags.get("addr:full")
                        or ", ".join(
                            str(tags[key]).strip()
                            for key in ("addr:housenumber", "addr:street", "addr:suburb", "addr:city", "addr:postcode")
                            if tags.get(key)
                        )
                        or None,
                        "lat": float(lat),
                        "lon": float(lon),
                        "distance_meters": _distance_meters(
                            latitude, longitude, float(lat), float(lon)
                        ),
                        "opening_hours": tags.get("opening_hours"),
                        "cuisine": tags.get("cuisine"),
                        "fee": tags.get("fee"),
                        "charge": tags.get("charge"),
                        "checked_at": checked_at,
                        "website": tags.get("website") or tags.get("contact:website"),
                        "map_url": f"https://www.openstreetmap.org/{element.get('type')}/{element.get('id')}",
                        "source": "OpenStreetMap",
                    }
                )

            landmark_categories = {
                "Tourist attraction",
                "Historic site",
                "Museum",
                "Art gallery",
                "Place of worship",
                "Nature reserve",
                "Park",
                "Theme park",
            }
            landmarks = sorted(
                (activity for activity in activities if activity["category"] in landmark_categories),
                key=lambda activity: activity["distance_meters"],
            )
            food_categories = {"Restaurant", "Cafe", "Street food", "Food court", "Local market"}
            food_places = sorted(
                (activity for activity in activities if activity["category"] in food_categories),
                key=lambda activity: activity["distance_meters"],
            )
            other_activities = sorted(
                (
                    activity for activity in activities
                    if activity["category"] not in landmark_categories
                    and activity["category"] not in food_categories
                ),
                key=lambda activity: activity["distance_meters"],
            )
            return landmarks[:20] + food_places[:18] + other_activities[:10]
        except (httpx.HTTPError, ValueError) as exc:
            last_error = exc

    raise RuntimeError(f"Live activity lookup is unavailable: {last_error}") from last_error
