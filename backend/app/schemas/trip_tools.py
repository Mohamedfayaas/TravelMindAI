from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field
from typing import Dict, List, Literal


class BookingLinksOut(BaseModel):
    destination: str
    start_date: date
    end_date: date
    travelers: int
    flights: str
    trains: str
    buses: str
    hotels: str
    sightseeing: str


BookingProvider = Literal["flights", "trains", "buses", "hotels", "sightseeing"]
BookingStatusValue = Literal["pending", "confirmed", "cancelled"]


class BookingStatusUpdate(BaseModel):
    status: BookingStatusValue
    note: str | None = Field(default=None, max_length=500)


class BookingStatusOut(BaseModel):
    id: int
    provider: BookingProvider
    status: BookingStatusValue
    note: str | None = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LocalEvent(BaseModel):
    id: str
    title: str
    date: date
    venue: str


class LocalEventsOut(BaseModel):
    events: List[LocalEvent]


class LocalActivity(BaseModel):
    id: str
    name: str
    category: str
    address: str | None = None
    lat: float | None = None
    lon: float | None = None
    distance_meters: int
    opening_hours: str | None = None
    cuisine: str | None = None
    fee: str | None = None
    charge: str | None = None
    checked_at: datetime | None = None
    website: str | None = None
    map_url: str
    source: str
    klook_url: str


class LocalActivitiesOut(BaseModel):
    activities: List[LocalActivity]


class RouteStopOut(BaseModel):
    name: str
    lat: float
    lon: float


class RouteLegOut(BaseModel):
    origin: str
    destination: str
    distance_meters: float
    duration_seconds: float


class DayRouteEstimateOut(BaseModel):
    day_number: int
    distance_meters: float
    duration_seconds: float
    recommended_duration_seconds: int
    stops: List[RouteStopOut]
    legs: List[RouteLegOut]
    google_maps_url: str


class RouteEstimatesOut(BaseModel):
    source: str = "OSRM"
    includes_live_traffic: bool = False
    days: List[DayRouteEstimateOut]


class EmergencyInfoOut(BaseModel):
    police: str
    ambulance: str
    embassy_advice: str

    model_config = ConfigDict(from_attributes=True)


class RiskAnalysisOut(BaseModel):
    risk_score: int
    risk_level: str
    summary: str
    safety_meter: int
    risk_factors: List[str]
    suggested_actions: List[str]
    emergency_contacts: EmergencyInfoOut
    # Weather and air quality factors
    weather_risk_score: int = 0  # 0-100: impact on trip
    air_quality_index: int | None = None  # 0-500: air quality metric
    weather_alerts: List[str] = []
    weather_forecast_alerts: List[str] = []
    air_quality_alerts: List[str] = []


class MoodImage(BaseModel):
    url: str
    alt: str


class MoodBoardOut(BaseModel):
    images: List[MoodImage]

    model_config = ConfigDict(from_attributes=True)


class SplitCostIn(BaseModel):
    travelers: int | None = None


class SplitParticipant(BaseModel):
    participant: str
    amount: int


class SplitCostOut(BaseModel):
    per_person: int
    total: int
    breakdown: List[SplitParticipant]

    model_config = ConfigDict(from_attributes=True)


class MultiCityLegIn(BaseModel):
    city_name: str
    leg_order: int
    arrival_date: date
    departure_date: date
    transit_notes: str | None = None


class MultiCityLegOut(BaseModel):
    id: int
    city_name: str
    leg_order: int
    arrival_date: date
    departure_date: date
    transit_notes: str | None = None

    model_config = ConfigDict(from_attributes=True)


class SurpriseMeIn(BaseModel):
    budget: int | None = None
    start_date: date | None = None
    end_date: date | None = None
    interests: List[str] | None = None


class SurpriseMeOut(BaseModel):
    destination: str
    reason: str | None = None

    model_config = ConfigDict(from_attributes=True)
