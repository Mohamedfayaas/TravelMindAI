"""Application configuration via pydantic-settings."""
from __future__ import annotations

import os
from pathlib import Path
from typing import ClassVar, List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    # .env lives at the repository backend root (two levels above this file)
    env_file_path: ClassVar[Path] = Path(__file__).resolve().parents[2] / ".env"
    model_config = SettingsConfigDict(
        env_file=str(env_file_path),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    APP_NAME: str = "TravelMind - Travel Planner API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./travel_planner.db"

    # Security
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS: int = 24

    # AI provider
    AI_PROVIDER: str = "openai"

    # OpenAI (or OpenRouter endpoint)
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_API_BASE_URL: str = "https://api.openai.com/v1"

    # Gemini / Google Generative AI
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.0-flash"
    GEMINI_API_URL: str = "https://generativelanguage.googleapis.com/v1"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:3001,http://localhost:3001,http://127.0.0.1:5173,http://127.0.0.1:8000"

    # External APIs
    WEATHER_API_KEY: Optional[str] = None
    WEATHER_PROVIDER: str = "openweathermap"  # openweathermap
    CURRENCY_API_URL: str = "https://api.exchangerate.host"
    AIR_QUALITY_API_KEY: Optional[str] = None
    GOOGLE_MAPS_API_KEY: Optional[str] = None

    # Rate Limiting
    RATE_LIMIT_TRIPS_PER_HOUR: int = 10

    @field_validator("OPENAI_API_KEY", "GEMINI_API_KEY", mode="before")
    @classmethod
    def normalize_api_keys(cls, v: str | None) -> str | None:
        if isinstance(v, str):
            v = v.strip()
            return v or None
        return v

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def cors_origins_list(self) -> list:
        """Parse CORS_ORIGINS string into a list of origins."""
        if isinstance(self.CORS_ORIGINS, str) and self.CORS_ORIGINS:
            return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
        return []


# Global settings instance
settings = Settings()


# Ensure data directory exists for SQLite
if settings.is_sqlite and "./" in settings.DATABASE_URL:
    db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///./", "")
    os.makedirs(Path(db_path).parent, exist_ok=True)
