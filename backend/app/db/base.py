"""SQLAlchemy 2.0 async database setup — engine, session, base."""
from __future__ import annotations

from pathlib import Path
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy import event
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


def _database_url() -> str:
    database_url = settings.DATABASE_URL
    relative_prefix = "sqlite+aiosqlite:///./"
    if not database_url.startswith(relative_prefix):
        return database_url

    database_path = (settings.env_file_path.parent / database_url[len(relative_prefix):]).resolve()
    return f"sqlite+aiosqlite:///{database_path.as_posix()}"


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    pass


# ── Engine ──────────────────────────────────────────────────────────

engine = create_async_engine(
    _database_url(),
    echo=settings.DEBUG and settings.ENVIRONMENT == "development",
    future=True,
    # SQLite-specific: avoid thread affinity and allow transient write locks to clear.
    connect_args={"check_same_thread": False, "timeout": 30} if settings.is_sqlite else {},
)

if settings.is_sqlite:
    @event.listens_for(engine.sync_engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

# ── Session Factory ─────────────────────────────────────────────────

AsyncSessionLocal = async_sessionmaker[
    AsyncSession
](
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


# ── Dependency ──────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: yield an async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
