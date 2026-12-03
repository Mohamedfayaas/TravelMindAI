"""Maps helper: geocoding and reverse geocoding. Uses Google Maps Geocoding
if API key provided; otherwise falls back to Nominatim (OpenStreetMap).
"""
from __future__ import annotations

import logging
import re
from typing import Any, Dict, Optional

import httpx

from app.core.config import settings
from app.services.cache_service import CacheService

logger = logging.getLogger(__name__)

def _canonicalize_geocode_address(address: str) -> str:
    normalized = re.sub(r"[^a-z0-9]", "", address.lower())
    if any(alias in normalized for alias in ("tuticorn", "tuticorin", "thoothukudi")):
        return "Thoothukudi, Tamil Nadu, India"
    return address


async def geocode(address: str) -> Dict[str, Any]:
    cache_key = f"geocode:{address}"
    cs = CacheService()
    if cs and cs.available:
        cached = cs.get(cache_key)
        if cached:
            try:
                import json

                return json.loads(cached)
            except Exception:
                pass

    address = _canonicalize_geocode_address(address)
    provider_used = None
    if settings.GOOGLE_MAPS_API_KEY:
        provider_used = "google"
        url = "https://maps.googleapis.com/maps/api/geocode/json"
        params = {"address": address, "key": settings.GOOGLE_MAPS_API_KEY}
    else:
        provider_used = "nominatim"
        url = "https://nominatim.openstreetmap.org/search"
        params = {"q": address, "format": "json", "limit": 5}

    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url, params=params, headers={"User-Agent": "TravelMind/1.0"})
        r.raise_for_status()
        data = r.json()

    if cs and cs.available:
        try:
            import json
            cs.set(cache_key, json.dumps(data), ttl_seconds=86400)
        except Exception:
            pass

    # Normalize best-effort
    normalized = {}
    try:
        if provider_used == "google":
            results = data.get("results", [])
            if results:
                r = results[0]
                loc = r.get("geometry", {}).get("location", {})
                normalized = {"lat": loc.get("lat"), "lon": loc.get("lng"), "display_name": r.get("formatted_address"), "provider": provider_used}
        else:
            # Nominatim returns a list
            if isinstance(data, list) and len(data) > 0:
                r = data[0]
                normalized = {"lat": float(r.get("lat")), "lon": float(r.get("lon")), "display_name": r.get("display_name"), "provider": provider_used}
    except Exception:
        normalized = {}

    return {"raw": data, "normalized": normalized}


async def reverse_geocode(lat: float, lon: float) -> Dict[str, Any]:
    cache_key = f"revgeocode:{lat:.4f}:{lon:.4f}"
    cs = CacheService()
    if cs and cs.available:
        cached = cs.get(cache_key)
        if cached:
            try:
                import json

                return json.loads(cached)
            except Exception:
                pass

    provider_used = None
    if settings.GOOGLE_MAPS_API_KEY:
        provider_used = "google"
        url = "https://maps.googleapis.com/maps/api/geocode/json"
        params = {"latlng": f"{lat},{lon}", "key": settings.GOOGLE_MAPS_API_KEY}
    else:
        provider_used = "nominatim"
        url = "https://nominatim.openstreetmap.org/reverse"
        params = {"lat": lat, "lon": lon, "format": "json"}

    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url, params=params, headers={"User-Agent": "TravelMind/1.0"})
        r.raise_for_status()
        data = r.json()

    if cs and cs.available:
        try:
            import json
            cs.set(cache_key, json.dumps(data), ttl_seconds=86400)
        except Exception:
            pass

    # Normalize
    normalized = {}
    try:
        if provider_used == "google":
            results = data.get("results", [])
            if results:
                r = results[0]
                loc = r.get("geometry", {}).get("location", {})
                normalized = {"lat": loc.get("lat"), "lon": loc.get("lng"), "display_name": r.get("formatted_address"), "provider": provider_used}
        else:
            # Nominatim reverse returns single object
            if isinstance(data, dict):
                normalized = {"lat": float(data.get("lat")) if data.get("lat") else lat, "lon": float(data.get("lon")) if data.get("lon") else lon, "display_name": data.get("display_name"), "provider": provider_used}
    except Exception:
        normalized = {}

    return {"raw": data, "normalized": normalized}
