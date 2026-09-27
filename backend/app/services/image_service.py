from datetime import datetime, timedelta
from typing import List, Dict
import os
import logging
import httpx

log = logging.getLogger(__name__)

# Simple in-memory cache with 7-day TTL for mood board images.
_CACHE: Dict[str, Dict] = {}

# Sample images per destination (fallback). Kept as safe default.
_SAMPLE_IMAGES = {
    "Paris": [
        "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=1200&q=80&auto=format&fit=crop",
        "https://images.unsplash.com/photo-1491553895911-0055eca6402d?w=1200&q=80&auto=format&fit=crop",
        "https://images.unsplash.com/photo-1508057198894-247b23fe5ade?w=1200&q=80&auto=format&fit=crop",
        "https://images.unsplash.com/photo-1472214103451-9374bd1c798e?w=1200&q=80&auto=format&fit=crop",
    ],
    "Tokyo": [
        "https://images.unsplash.com/photo-1506354666786-959d6d497f1a?w=1200&q=80&auto=format&fit=crop",
        "https://images.unsplash.com/photo-1549693578-d683be217e58?w=1200&q=80&auto=format&fit=crop",
        "https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=1200&q=80&auto=format&fit=crop",
    ],
}


def _normalize_key(destination: str) -> str:
    return destination.split(",")[0].strip()


def _fetch_unsplash_images(query: str, per_page: int = 6) -> List[Dict]:
    """Query Unsplash for images. Returns list of {url, alt} dicts.

    Requires environment variable `UNSPLASH_ACCESS_KEY`. If absent or the
    request fails, this returns an empty list.
    """
    access_key = os.environ.get("UNSPLASH_ACCESS_KEY")
    if not access_key:
        return []

    url = "https://api.unsplash.com/search/photos"
    headers = {"Accept-Version": "v1", "Authorization": f"Client-ID {access_key}"}
    params = {"query": query, "per_page": per_page}
    try:
        resp = httpx.get(url, headers=headers, params=params, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        results = []
        for r in data.get("results", []):
            # Prefer regular/full size URLs
            img_url = r.get("urls", {}).get("regular") or r.get("urls", {}).get("full")
            alt = r.get("alt_description") or r.get("description") or query
            if img_url:
                results.append({"url": img_url, "alt": alt})
        return results
    except Exception as e:
        log.warning("Unsplash request failed: %s", e)
        return []


def get_moodboard_images(destination: str, limit: int = 4) -> List[Dict]:
    """Return a list of image objects for the given destination.

    Uses a TTL cache and will try Unsplash when `UNSPLASH_ACCESS_KEY` is set.
    Falls back to `_SAMPLE_IMAGES` when necessary.
    """
    key = _normalize_key(destination)
    now = datetime.utcnow()
    # Check cache
    entry = _CACHE.get(key)
    if entry and entry["expiry"] > now:
        return entry["images"][:limit]

    # Try external provider first
    imgs = _fetch_unsplash_images(key, per_page=max(limit, 6))

    # If provider failed, use local samples
    if not imgs:
        samples = _SAMPLE_IMAGES.get(key, [])
        if not samples:
            samples = [
                "https://images.unsplash.com/photo-1508766206392-8bd5cf550d1e?w=1200&q=80&auto=format&fit=crop",
                "https://images.unsplash.com/photo-1491553895911-0055eca6402d?w=1200&q=80&auto=format&fit=crop",
                "https://images.unsplash.com/photo-1472214103451-9374bd1c798e?w=1200&q=80&auto=format&fit=crop",
                "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?w=1200&q=80&auto=format&fit=crop",
            ]
        imgs = [{"url": u, "alt": f"{key} mood image"} for u in samples]

    # Cache for 7 days
    _CACHE[key] = {"images": imgs, "expiry": now + timedelta(days=7)}
    return imgs[:limit]
