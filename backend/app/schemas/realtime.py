from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any, List, Optional


class WeatherOut(BaseModel):
    raw: Any
    normalized: Optional[dict] = None


class ForecastOut(BaseModel):
    raw: Any
    normalized: Optional[List[dict]] = None


class AirQualityOut(BaseModel):
    raw: Any
    normalized: Optional[dict] = None


class CurrencyRateOut(BaseModel):
    base: str
    target: str
    rate: float


class CurrencyConvertOut(BaseModel):
    base: str
    target: str
    amount: float
    converted: float


class GeocodeOut(BaseModel):
    raw: Any
    normalized: Optional[dict] = None


class WeatherDTO(BaseModel):
    temp_c: Optional[float] = None
    feels_like_c: Optional[float] = None
    description: Optional[str] = None
    humidity: Optional[int] = None
    wind_speed_m_s: Optional[float] = None
    sunrise: Optional[str] = None
    sunset: Optional[str] = None
    provider: Optional[str] = None


class ForecastDayDTO(BaseModel):
    date: str
    temp_min_c: Optional[float] = None
    temp_max_c: Optional[float] = None
    precipitation_mm: Optional[float] = None
    description: Optional[str] = None


class AirQualityDTO(BaseModel):
    aqi: Optional[int] = None
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    o3: Optional[float] = None
    provider: Optional[str] = None


class GeocodeDTO(BaseModel):
    lat: Optional[float] = None
    lon: Optional[float] = None
    display_name: Optional[str] = None
    provider: Optional[str] = None
