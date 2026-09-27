"""Logging handler that persists WARNING/ERROR records to the database.

This handler schedules async writes to the `log_error_to_db` helper so
application logs (WARN/ERROR) are available in the admin `error_logs` table.
"""
from __future__ import annotations

import asyncio
import logging
import threading
from typing import Optional

from app.core.error_logger import log_error_to_db
from app.core.logging_context import request_path_var, user_id_var


class DBLogHandler(logging.Handler):
    """A logging.Handler that writes log records into the DB asynchronously.

    emit() is safe to call from sync threads; if an asyncio loop is running
    it schedules `log_error_to_db` with `asyncio.create_task`. Otherwise it
    falls back to running the coroutine in a short-lived thread via
    `asyncio.run` to avoid blocking the caller.
    """

    def __init__(self, level: int = logging.ERROR):
        super().__init__(level)

    def emit(self, record: logging.LogRecord) -> None:  # pragma: no cover - integration
        try:
            msg = self.format(record)
            level = record.levelname

            # Prefer full exception stack if present
            metadata: Optional[str] = None
            if record.exc_info:
                try:
                    import traceback as _tb

                    metadata = "".join(_tb.format_exception(*record.exc_info))
                except Exception:
                    metadata = str(record.exc_info)
            else:
                metadata = record.getMessage()

            # If an asyncio loop is running, schedule the DB write
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            # Read request-scoped context if available
            try:
                request_path = request_path_var.get()
            except Exception:
                request_path = None
            try:
                user_id = user_id_var.get()
            except Exception:
                user_id = None

            if loop and loop.is_running():
                asyncio.create_task(log_error_to_db(level, msg, metadata=metadata, user_id=user_id, request_path=request_path))
            else:
                # Not in an event loop: run in a background thread
                def _runner():
                    try:
                        asyncio.run(log_error_to_db(level, msg, metadata=metadata, user_id=user_id, request_path=request_path))
                    except Exception:
                        # suppress to avoid interfering with caller
                        pass

                t = threading.Thread(target=_runner, daemon=True)
                t.start()
        except Exception:
            # Ensure logging infrastructure doesn't raise
            try:
                self.handleError(record)
            except Exception:
                pass
