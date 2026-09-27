from datetime import date
from pydantic import BaseModel, ConfigDict
from typing import List, Dict


class BookingLinksOut(BaseModel):
    skyscanner: str
    booking: str


class LocalEvent(BaseModel):
    id: str
    title: str
    date: date
    venue: str


class LocalEventsOut(BaseModel):
    events: List[LocalEvent]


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
