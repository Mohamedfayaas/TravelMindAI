"""Road route estimates from the OSRM routing service."""
from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlencode

import httpx


def build_google_maps_directions_url(stops: list[dict[str, Any]]) -> str:
    if len(stops) < 2:
        raise ValueError("A route needs at least two mapped stops")

    params = {
        "api": "1",
        "origin": f"{stops[0]['lat']},{stops[0]['lon']}",
        "destination": f"{stops[-1]['lat']},{stops[-1]['lon']}",
        "travelmode": "driving",
    }
    if len(stops) > 2:
        params["waypoints"] = "|".join(
            f"{stop['lat']},{stop['lon']}" for stop in stops[1:-1]
        )
    return "https://www.google.com/maps/dir/?" + urlencode(params)


async def get_driving_route(stops: list[dict[str, Any]]) -> dict[str, Any]:
    """Fetch an OSRM road estimate; coordinates are latitude/longitude pairs."""
    if len(stops) < 2:
        raise ValueError("A route needs at least two mapped stops")
    if len(stops) > 25:
        raise ValueError("A route cannot contain more than 25 stops")

    coordinates = []
    for stop in stops:
        lat, lon = stop.get("lat"), stop.get("lon")
        if (
            not isinstance(lat, (int, float))
            or not isinstance(lon, (int, float))
            or not -90 <= lat <= 90
            or not -180 <= lon <= 180
        ):
            raise ValueError("A route stop has invalid coordinates")
        coordinates.append(f"{lon:.6f},{lat:.6f}")

    base_url = os.getenv(
        "OSRM_ROUTING_BASE_URL", "https://router.project-osrm.org"
    ).rstrip("/")
    url = f"{base_url}/route/v1/driving/{';'.join(coordinates)}"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                url,
                params={"overview": "false", "steps": "false", "alternatives": "false"},
                headers={"User-Agent": "TravelMind/1.0 (trip route estimates)"},
            )
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RuntimeError(f"Route estimates are unavailable: {exc}") from exc

    routes = payload.get("routes")
    if payload.get("code") != "Ok" or not routes:
        raise RuntimeError("OSRM did not return a route for these mapped stops")

    route = routes[0]
    legs = route.get("legs") or []
    if len(legs) != len(stops) - 1:
        raise RuntimeError("OSRM returned an incomplete route")

    return {
        "distance_meters": float(route["distance"]),
        "duration_seconds": float(route["duration"]),
        "legs": [
            {
                "origin": stops[index]["name"],
                "destination": stops[index + 1]["name"],
                "distance_meters": float(leg["distance"]),
                "duration_seconds": float(leg["duration"]),
            }
            for index, leg in enumerate(legs)
        ],
    }
