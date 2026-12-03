"""Permanently remove accounts whose recovery window has expired."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db.base import AsyncSessionLocal
from app.models.user import User

logger = logging.getLogger(__name__)
ACCOUNT_RECOVERY_DAYS = 30
PURGE_INTERVAL_SECONDS = 24 * 60 * 60


async def purge_expired_account_deletions() -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=ACCOUNT_RECOVERY_DAYS)
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(User).where(User.deletion_requested_at <= cutoff)
        )
        expired_users = result.scalars().all()
        for user in expired_users:
            await db.delete(user)
        await db.commit()
        return len(expired_users)


async def run_account_purge_monitor() -> None:
    while True:
        try:
            purged_count = await purge_expired_account_deletions()
            if purged_count:
                logger.info("Permanently deleted %s expired account(s)", purged_count)
        except Exception:
            logger.exception("Could not purge expired account deletion requests")
        await asyncio.sleep(PURGE_INTERVAL_SECONDS)
