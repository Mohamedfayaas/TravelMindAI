"""Real-time API endpoints: weather, forecast, air-quality, currency, maps."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.services.weather_service import get_current_weather, get_forecast
from app.services.air_quality_service import get_air_quality
from app.services.currency_service import get_rate, convert
from app.services.maps_service import geocode, reverse_geocode
from app.schemas.realtime import WeatherOut, ForecastOut, AirQualityOut, CurrencyRateOut, CurrencyConvertOut, GeocodeOut

router = APIRouter(prefix="/realtime", tags=["Realtime"])


@router.get("/weather", response_model=WeatherOut)
async def weather(lat: float, lon: float):
    try:
        data = await get_current_weather(lat, lon)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/forecast", response_model=ForecastOut)
async def forecast(lat: float, lon: float, days: int = Query(5, ge=1, le=14)):
    try:
        data = await get_forecast(lat, lon, days=days)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/air-quality", response_model=AirQualityOut)
async def air_quality(lat: float, lon: float):
    try:
        data = await get_air_quality(lat, lon)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/currency/rate", response_model=CurrencyRateOut)
async def currency_rate(base: str = Query("USD"), target: str = Query("EUR")):
    rate = await get_rate(base, target)
    if rate is None:
        raise HTTPException(status_code=502, detail="Rate provider error")
    return {"base": base.upper(), "target": target.upper(), "rate": float(rate)}


@router.get("/currency/convert", response_model=CurrencyConvertOut)
async def currency_convert(amount: float = Query(..., gt=0), base: str = Query("USD"), target: str = Query("EUR")):
    converted = await convert(amount, base, target)
    if converted is None:
        raise HTTPException(status_code=502, detail="Conversion failed")
    return {"base": base.upper(), "target": target.upper(), "amount": amount, "converted": converted}


@router.get("/geocode", response_model=GeocodeOut)
async def geocode_addr(q: str = Query(..., min_length=1)):
    data = await geocode(q)
    return data


@router.get("/reverse-geocode", response_model=GeocodeOut)
async def reverse_geocode_route(lat: float, lon: float):
    data = await reverse_geocode(lat, lon)
    return data
