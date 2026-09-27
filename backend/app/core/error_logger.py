"""Utility to persist error logs into the database for admin inspection.

This module provides a small async helper that can be called from exception
handlers or other places to record structured error logs into the `error_logs`
table without raising further exceptions.
"""
from __future__ import annotations

import traceback
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import AsyncSessionLocal
from app.models.logging import ErrorLog


async def log_error_to_db(level: str, message: str, metadata: Optional[str] = None, *, user_id: Optional[int] = None, request_path: Optional[str] = None) -> None:
    """Persist an error log row. This is best-effort and will swallow exceptions.

    Args:
        level: e.g. "ERROR", "WARN", "INFO"
        message: brief message
        metadata: optional JSON or stack information
    """
    try:
        async with AsyncSessionLocal() as session:  # type: AsyncSession
            err = ErrorLog(level=level, message=message, metadata_json=metadata, user_id=user_id, request_path=request_path)
            session.add(err)
            await session.commit()
    except Exception:
        # Avoid raising from logging — best effort only
        try:
            # as a last resort, print a compact trace
            print("[error_logger] failed to persist log:", traceback.format_exc())
        except Exception:
            pass
