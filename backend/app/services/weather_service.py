"""Weather service wrapper (OpenWeatherMap primary, fallback to public APIs).

Provides: get_current_weather(lat, lon) and get_forecast(lat, lon).
Uses `app.services.cache_service.CacheService` when available to cache responses.
"""
from __future__ import annotations

import logging
from typing import Optional, Dict, Any

import httpx

from app.core.config import settings
from app.services.cache_service import CacheService

logger = logging.getLogger(__name__)


async def _fetch(url: str, params: dict | None = None) -> dict:
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()


async def get_current_weather(lat: float, lon: float) -> Dict[str, Any]:
    """Return current weather data for coordinates."""
    cache_key = f"weather:current:{lat:.4f}:{lon:.4f}"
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
    if settings.WEATHER_PROVIDER == "openweathermap" and settings.WEATHER_API_KEY:
        provider_used = "openweathermap"
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {"lat": lat, "lon": lon, "appid": settings.WEATHER_API_KEY, "units": "metric"}
        data = await _fetch(url, params)
    else:
        # Fallback: use Open-Meteo (no key) for current weather
        provider_used = "open-meteo"
        url = "https://api.open-meteo.com/v1/forecast"
        params = {"latitude": lat, "longitude": lon, "current_weather": True}
        data = await _fetch(url, params)

    if cs and cs.available:
        try:
            import json

            cs.set(cache_key, json.dumps(data), ttl_seconds=300)
        except Exception:
            pass

    # Build normalized view
    normalized: Dict[str, Any] = {}
    try:
        if provider_used == "openweathermap":
            normalized = {
                "temp_c": data.get("main", {}).get("temp"),
                "feels_like_c": data.get("main", {}).get("feels_like"),
                "description": None if not data.get("weather") else data.get("weather")[0].get("description"),
                "humidity": data.get("main", {}).get("humidity"),
                "wind_speed_m_s": data.get("wind", {}).get("speed"),
                "sunrise": None if not data.get("sys") else data.get("sys").get("sunrise"),
                "sunset": None if not data.get("sys") else data.get("sys").get("sunset"),
                "provider": provider_used,
            }
        else:
            # Open-Meteo current_weather format
            cw = data.get("current_weather", {})
            normalized = {
                "temp_c": cw.get("temperature"),
                "feels_like_c": None,
                "description": f"weathercode:{cw.get('weathercode')}",
                "humidity": None,
                "wind_speed_m_s": cw.get("windspeed"),
                "sunrise": None,
                "sunset": None,
                "provider": provider_used,
            }
    except Exception:
        normalized = {}

    return {"raw": data, "normalized": normalized}


async def get_forecast(lat: float, lon: float, days: int = 5) -> Dict[str, Any]:
    cache_key = f"weather:forecast:{lat:.4f}:{lon:.4f}:{days}d"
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
    if settings.WEATHER_PROVIDER == "openweathermap" and settings.WEATHER_API_KEY:
        provider_used = "openweathermap"
        url = "https://api.openweathermap.org/data/2.5/forecast"
        params = {"lat": lat, "lon": lon, "appid": settings.WEATHER_API_KEY, "units": "metric", "cnt": days * 8}
        data = await _fetch(url, params)
    else:
        provider_used = "open-meteo"
        url = "https://api.open-meteo.com/v1/forecast"
        params = {"latitude": lat, "longitude": lon, "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum", "timezone": "UTC", "forecast_days": days}
        data = await _fetch(url, params)

    if cs and cs.available:
        try:
            import json

            cs.set(cache_key, json.dumps(data), ttl_seconds=900)
        except Exception:
            pass

    # Normalize forecast into list of day dicts
    normalized_list = []
    try:
        if provider_used == "openweathermap":
            # openweathermap returns list of 3-hour items; reduce to daily buckets by date
            from collections import defaultdict

            buckets = defaultdict(list)
            for item in data.get("list", []):
                dt_txt = item.get("dt_txt")
                if not dt_txt:
                    continue
                date = dt_txt.split(" ")[0]
                buckets[date].append(item)

            for date, items in list(buckets.items())[:days]:
                temps = [it.get("main", {}).get("temp") for it in items if it.get("main")]
                temp_min = min(temps) if temps else None
                temp_max = max(temps) if temps else None
                desc = None
                if items and items[0].get("weather"):
                    desc = items[0].get("weather")[0].get("description")
                normalized_list.append({"date": date, "temp_min_c": temp_min, "temp_max_c": temp_max, "precipitation_mm": None, "description": desc})
        else:
            # Open-Meteo daily arrays
            daily = data.get("daily", {})
            dates = daily.get("time", [])
            tmin = daily.get("temperature_2m_min", [])
            tmax = daily.get("temperature_2m_max", [])
            precip = daily.get("precipitation_sum", [])
            for i, d in enumerate(dates[:days]):
                normalized_list.append({
                    "date": d,
                    "temp_min_c": tmin[i] if i < len(tmin) else None,
                    "temp_max_c": tmax[i] if i < len(tmax) else None,
                    "precipitation_mm": precip[i] if i < len(precip) else None,
                    "description": None,
                })
    except Exception:
        normalized_list = []

    return {"raw": data, "normalized": normalized_list}
