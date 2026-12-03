"""FastAPI dependencies: auth, DB session, rate limiting."""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.security import decode_access_token
from app.db.base import AsyncSessionLocal, get_db
from app.models.user import User
from app.services.cache_service import CacheService

# ── Auth Scheme ─────────────────────────────────────────────────────

security_scheme = HTTPBearer(auto_error=False)


# ── Cache Service ───────────────────────────────────────────────────

cache_service: Optional[CacheService] = None


def get_cache_service() -> Optional[CacheService]:
    """Get or create the Redis cache service singleton."""
    global cache_service
    if cache_service is None:
        try:
            cache_service = CacheService()
        except Exception:
            cache_service = None  # Redis unavailable — graceful degradation
    return cache_service


# ── Current User ────────────────────────────────────────────────────

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Dependency: extract and validate JWT, return authenticated User.

    Raises 401 if token is missing, invalid, or expired.
    Raises 404 if user no longer exists.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    from sqlalchemy import select
    result = await db.execute(
        select(User).options(selectinload(User.preferences)).where(User.id == int(user_id))
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    if user.deletion_requested_at is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account deletion is pending. Restore your account using the recovery email link.",
        )

    return user


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Same as get_current_user but returns None instead of 401."""
    try:
        return await get_current_user(credentials, db)
    except HTTPException:
        return None


async def get_current_admin(user: User = Depends(get_current_user)) -> User:
    """Dependency: ensure current user is an admin."""
    if getattr(user, "role", None) != getattr(type(user).Role, "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return user


# ── DB Session (re-export) ──────────────────────────────────────────

__all__ = [
    "get_current_user",
    "get_current_user_optional",
    "get_db",
    "get_cache_service",
    "security_scheme",
]
