"""Air quality wrapper using OpenWeatherMap Air Pollution API if available,
otherwise falls back to OpenAQ if network allows.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import httpx

from app.core.config import settings
from app.services.cache_service import CacheService

logger = logging.getLogger(__name__)


async def get_air_quality(lat: float, lon: float) -> Dict[str, Any]:
    cache_key = f"airq:{lat:.4f}:{lon:.4f}"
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
    if settings.WEATHER_API_KEY:
        provider_used = "openweathermap"
        url = "http://api.openweathermap.org/data/2.5/air_pollution"
        params = {"lat": lat, "lon": lon, "appid": settings.WEATHER_API_KEY}
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            data = r.json()
    else:
        # Fallback to OpenAQ
        provider_used = "openaq"
        url = "https://api.openaq.org/v2/latest"
        params = {"coordinates": f"{lat},{lon}", "radius": 10000, "limit": 1}
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            data = r.json()

    if cs and cs.available:
        try:
            import json
            cs.set(cache_key, json.dumps(data), ttl_seconds=900)
        except Exception:
            pass

    # Normalize
    normalized: Dict[str, Optional[float]] = {}
    try:
        if provider_used == "openweathermap":
            # openweathermap: {'list':[{'main':{'aqi':n}, 'components':{...}}]}
            lst = data.get("list", [])
            if lst:
                first = lst[0]
                main = first.get("main", {})
                comps = first.get("components", {})
                normalized = {
                    "aqi": main.get("aqi"),
                    "pm25": comps.get("pm2_5") if comps else None,
                    "pm10": comps.get("pm10") if comps else None,
                    "o3": comps.get("o3") if comps else None,
                    "provider": provider_used,
                }
        else:
            # OpenAQ: results array with measurements
            results = data.get("results", [])
            if results:
                first = results[0]
                measurements = first.get("measurements", [])
                # pick common measures
                m = {me.get("parameter"): me.get("value") for me in measurements}
                normalized = {
                    "aqi": None,
                    "pm25": m.get("pm25") or m.get("pm2.5"),
                    "pm10": m.get("pm10"),
                    "o3": m.get("o3"),
                    "provider": provider_used,
                }
    except Exception:
        normalized = {}

    return {"raw": data, "normalized": normalized}
