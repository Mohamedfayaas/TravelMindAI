"""Currency conversion service using exchangerate.host as a free provider.

Provides conversion and rate lookup. Uses cache when available.
"""
from __future__ import annotations

import logging
from typing import Optional

import httpx

from app.core.config import settings
from app.services.cache_service import CacheService

logger = logging.getLogger(__name__)


async def _fetch(url: str, params: dict | None = None) -> dict:
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()


async def get_rate(base: str, target: str) -> Optional[float]:
    """Get latest exchange rate from base to target."""
    base = base.upper()
    target = target.upper()
    cache_key = f"currency:rate:{base}:{target}"
    cs = CacheService()
    if cs and cs.available:
        cached = cs.get(cache_key)
        if cached:
            try:
                return float(cached)
            except Exception:
                pass

    url = f"{settings.CURRENCY_API_URL}/latest"
    params = {"base": base, "symbols": target}
    data = await _fetch(url, params)
    rate = data.get("rates", {}).get(target)
    if rate and cs and cs.available:
        try:
            cs.set(cache_key, str(rate), ttl_seconds=3600)
        except Exception:
            pass
    return rate


async def convert(amount: float, base: str, target: str) -> Optional[float]:
    rate = await get_rate(base, target)
    if rate is None:
        return None
    return round(amount * float(rate), 6)
