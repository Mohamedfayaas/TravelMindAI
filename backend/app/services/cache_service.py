"""Redis-based caching and rate limiting service."""
from __future__ import annotations

import hashlib
import json
import logging
from typing import Optional

try:
    import redis
except ImportError:
    redis = None  # type: ignore

from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """Redis wrapper for caching and rate limiting."""

    def __init__(self):
        if redis is None:
            self.available = False
            self.client = None
            return
        try:
            self.client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=3,
                socket_timeout=3,
                retry_on_timeout=True,
            )
            self.client.ping()
            self.available = True
            logger.info("Redis connected")
        except Exception as e:
            self.available = False
            self.client = None
            logger.warning(f"Redis unavailable, running without cache: {e}")

    # ── Generic Cache ────────────────────────────────────────────────

    def get(self, key: str) -> Optional[str]:
        if not self.available:
            return None
        try:
            return self.client.get(key)
        except Exception:
            return None

    def set(self, key: str, value: str, ttl_seconds: int = 86400) -> bool:
        if not self.available:
            return False
        try:
            self.client.setex(key, ttl_seconds, value)
            return True
        except Exception:
            return False

    def delete(self, key: str) -> bool:
        if not self.available:
            return False
        try:
            self.client.delete(key)
            return True
        except Exception:
            return False

    # ── Trip Generation Cache ────────────────────────────────────────

    @staticmethod
    def _trip_cache_key(
        destination: str,
        start_date: str,
        end_date: str,
        budget: int,
        interests: list,
        travelers: int,
        preferences: Optional[dict] = None,
    ) -> str:
        """Deterministic cache key for trip generation parameters."""
        preference_key = json.dumps(preferences or {}, sort_keys=True, separators=(",", ":"))
        params = (
            f"{destination}:{start_date}:{end_date}:{budget}:"
            f"{','.join(sorted(interests))}:{travelers}:{preference_key}"
        )
        hash_val = hashlib.sha256(params.encode()).hexdigest()[:16]
        return f"trip_gen:v3:{hash_val}"

    def get_cached_itinerary(
        self,
        destination: str,
        start_date: str,
        end_date: str,
        budget: int,
        interests: list,
        travelers: int,
        preferences: Optional[dict] = None,
    ) -> Optional[dict]:
        key = self._trip_cache_key(
            destination, start_date, end_date, budget, interests, travelers, preferences
        )
        cached = self.get(key)
        if cached:
            try:
                return json.loads(cached)
            except json.JSONDecodeError:
                return None
        return None

    def cache_itinerary(
        self,
        destination: str,
        start_date: str,
        end_date: str,
        budget: int,
        interests: list,
        travelers: int,
        data: dict,
        ttl_seconds: int = 86400,
        preferences: Optional[dict] = None,
    ) -> bool:
        key = self._trip_cache_key(
            destination, start_date, end_date, budget, interests, travelers, preferences
        )
        try:
            return self.set(key, json.dumps(data), ttl_seconds)
        except Exception:
            return False

    # ── Rate Limiting ────────────────────────────────────────────────

    def is_rate_limited(self, user_id: int, action: str, limit: int, window_seconds: int = 3600) -> tuple[bool, int]:
        """Check if user has exceeded rate limit. Returns (is_limited, remaining)."""
        if not self.available:
            return False, limit  # Allow if Redis is down

        key = f"ratelimit:{action}:user_{user_id}"
        try:
            current = self.client.get(key)
            if current is None:
                self.client.setex(key, window_seconds, 1)
                return False, limit - 1

            count = int(current)
            if count >= limit:
                ttl = self.client.ttl(key)
                return True, max(0, ttl)

            self.client.incr(key)
            return False, limit - count - 1
        except Exception:
            return False, limit  # Fail open

    def get_retry_after(self, user_id: int, action: str) -> int:
        """Get seconds until rate limit resets."""
        if not self.available:
            return 0
        key = f"ratelimit:{action}:user_{user_id}"
        try:
            return max(0, self.client.ttl(key))
        except Exception:
            return 0
