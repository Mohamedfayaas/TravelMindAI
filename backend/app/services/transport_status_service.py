"""Provider integrations for live flight and Indian train running status."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from urllib.parse import quote

import httpx

from app.core.config import settings
from app.models.transport_status import TransportStatusTracker


class ProviderNotConfigured(Exception):
    """Raised when the required provider credential has not been configured."""


class TransportStatusNotFound(Exception):
    """Raised when a provider has no live record for the requested journey."""


class TransportProviderError(Exception):
    """Raised when a provider request fails or returns an invalid response."""


@dataclass(frozen=True)
class LiveTransportStatus:
    status: str
    delay_minutes: int | None
    current_location: str | None
    origin: str | None
    destination: str | None
    scheduled_departure: str | None
    estimated_departure: str | None
    scheduled_arrival: str | None
    estimated_arrival: str | None
    provider_name: str


def transport_alert_key(status: LiveTransportStatus) -> str | None:
    if status.status.casefold() in {"cancelled", "canceled"}:
        return "cancelled"
    if status.delay_minutes is not None and status.delay_minutes >= 15:
        return f"delay:{(status.delay_minutes // 15) * 15}"
    return None


def apply_live_status(
    tracker: TransportStatusTracker,
    status: LiveTransportStatus,
    *,
    now: datetime | None = None,
    record_alert_key: bool = True,
) -> bool:
    tracker.status = status.status
    tracker.delay_minutes = status.delay_minutes
    tracker.current_location = status.current_location
    tracker.origin = status.origin
    tracker.destination = status.destination
    tracker.scheduled_departure = status.scheduled_departure
    tracker.estimated_departure = status.estimated_departure
    tracker.scheduled_arrival = status.scheduled_arrival
    tracker.estimated_arrival = status.estimated_arrival
    tracker.provider_name = status.provider_name
    tracker.last_checked_at = now or datetime.now(timezone.utc)

    alert_key = transport_alert_key(status)
    alert_triggered = bool(
        tracker.alert_enabled and alert_key and alert_key != tracker.last_alert_key
    )
    if record_alert_key or alert_key is None:
        tracker.last_alert_key = alert_key
    return alert_triggered


def transport_alert_message(tracker: TransportStatusTracker) -> str:
    transport_name = "Flight" if tracker.mode == "flight" else "Train"
    if tracker.status and tracker.status.casefold() in {"cancelled", "canceled"}:
        return f"{transport_name} {tracker.identifier} has been cancelled."
    delay = tracker.delay_minutes or 0
    return f"{transport_name} {tracker.identifier} is delayed by {delay} minutes."


def provider_is_configured(mode: str) -> bool:
    if mode == "flight":
        return bool(settings.AVIATIONSTACK_API_KEY)
    if mode == "train":
        return bool(settings.INDIAN_RAIL_API_KEY)
    return False


def _text(value: object) -> str | None:
    if isinstance(value, str):
        return value.strip() or None
    return None


def _delay_minutes(value: object) -> int | None:
    if isinstance(value, int):
        return max(value, 0)
    if isinstance(value, str):
        match = re.search(r"-?\d+", value)
        if match:
            return max(int(match.group()), 0)
    return None


async def _fetch_flight_status(identifier: str, travel_date: date) -> LiveTransportStatus:
    api_key = settings.AVIATIONSTACK_API_KEY
    if not api_key:
        raise ProviderNotConfigured("Flight tracking needs an Aviationstack API key.")

    url = "https://api.aviationstack.com/v1/flights"
    params = {
        "access_key": api_key,
        "flight_iata": identifier,
        "flight_date": travel_date.isoformat(),
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise TransportProviderError("Flight status provider could not be reached.") from exc

    if not isinstance(payload, dict):
        raise TransportProviderError("Flight status provider returned an invalid response.")
    if payload.get("error"):
        raise TransportProviderError("Flight status provider rejected the request.")

    data = payload.get("data")
    if not isinstance(data, list):
        raise TransportProviderError("Flight status provider returned an invalid response.")

    flight = next(
        (
            item
            for item in data
            if isinstance(item, dict)
            and isinstance(item.get("flight"), dict)
            and _text(item["flight"].get("iata")) == identifier
        ),
        None,
    )
    if flight is None:
        raise TransportStatusNotFound("No flight status was found for that code and date.")

    departure = flight.get("departure") if isinstance(flight.get("departure"), dict) else {}
    arrival = flight.get("arrival") if isinstance(flight.get("arrival"), dict) else {}
    delays = [
        delay
        for delay in (
            _delay_minutes(departure.get("delay")),
            _delay_minutes(arrival.get("delay")),
        )
        if delay is not None
    ]

    return LiveTransportStatus(
        status=_text(flight.get("flight_status")) or "Status unavailable",
        delay_minutes=max(delays) if delays else None,
        current_location=None,
        origin=_text(departure.get("airport")),
        destination=_text(arrival.get("airport")),
        scheduled_departure=_text(departure.get("scheduled")),
        estimated_departure=_text(departure.get("estimated")),
        scheduled_arrival=_text(arrival.get("scheduled")),
        estimated_arrival=_text(arrival.get("estimated")),
        provider_name="Aviationstack",
    )


async def _fetch_train_status(identifier: str, travel_date: date) -> LiveTransportStatus:
    api_key = settings.INDIAN_RAIL_API_KEY
    if not api_key:
        raise ProviderNotConfigured("Train tracking needs an Indian Rail API key.")

    base_url = settings.INDIAN_RAIL_API_BASE_URL.rstrip("/")
    url = (
        f"{base_url}/livetrainstatus/apikey/{quote(api_key, safe='')}"
        f"/trainnumber/{quote(identifier, safe='')}/date/{travel_date:%Y%m%d}/"
    )
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise TransportProviderError("Train status provider could not be reached.") from exc

    if not isinstance(payload, dict):
        raise TransportProviderError("Train status provider returned an invalid response.")
    if str(payload.get("ResponseCode")) != "200" or payload.get("Message") != "SUCCESS":
        raise TransportStatusNotFound("No train status was found for that number and date.")

    station = payload.get("CurrentStation")
    station = station if isinstance(station, dict) else {}
    route = payload.get("TrainRoute")
    route = route if isinstance(route, list) else []
    route_stations = [item for item in route if isinstance(item, dict)]
    delays = [
        delay
        for delay in (
            _delay_minutes(station.get("DelayInArrival")),
            _delay_minutes(station.get("DelayInDeparture")),
        )
        if delay is not None
    ]
    current_position = _text(payload.get("CurrentPosition"))

    return LiveTransportStatus(
        status="Running" if station else (current_position or "Status unavailable"),
        delay_minutes=max(delays) if delays else None,
        current_location=_text(station.get("StationName")) or current_position,
        origin=_text(route_stations[0].get("StationName")) if route_stations else None,
        destination=_text(route_stations[-1].get("StationName")) if route_stations else None,
        scheduled_departure=_text(station.get("ScheduleDeparture")),
        estimated_departure=_text(station.get("ActualDeparture")),
        scheduled_arrival=_text(station.get("ScheduleArrival")),
        estimated_arrival=_text(station.get("ActualArrival")),
        provider_name="Indian Rail API",
    )


async def fetch_live_transport_status(
    mode: str, identifier: str, travel_date: date
) -> LiveTransportStatus:
    if mode == "flight":
        return await _fetch_flight_status(identifier, travel_date)
    if mode == "train":
        return await _fetch_train_status(identifier, travel_date)
    raise ValueError(f"Unsupported transport mode: {mode}")
