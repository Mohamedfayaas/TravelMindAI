import pytest
import asyncio

from sqlalchemy import select, func

from app.db.base import engine, Base, AsyncSessionLocal
from app.models.logging import ErrorLog
from app.core.error_logger import log_error_to_db


@pytest.mark.asyncio
async def test_log_error_to_db_creates_row():
    # Ensure tables exist for test DB
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Count existing rows
    async with AsyncSessionLocal() as session:
        r = await session.execute(select(func.count(ErrorLog.id)))
        before = int(r.scalar() or 0)

    # Persist a test error
    await log_error_to_db("ERROR", "pytest test error", metadata="trace-from-test")

    # Verify a row was added
    async with AsyncSessionLocal() as session:
        r = await session.execute(select(func.count(ErrorLog.id)))
        after = int(r.scalar() or 0)

    assert after == before + 1
