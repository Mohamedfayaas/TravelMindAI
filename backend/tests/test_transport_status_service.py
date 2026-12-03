from datetime import date

import pytest

import app.services.transport_status_service as service


class DummyResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class DummyClient:
    payload = {}
    requested_url = None
    requested_params = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, url, params=None):
        type(self).requested_url = url
        type(self).requested_params = params
        return DummyResponse(type(self).payload)


@pytest.mark.asyncio
async def test_flight_status_uses_secure_provider_request_and_normalizes_delay(monkeypatch):
    monkeypatch.setattr(service.settings, "AVIATIONSTACK_API_KEY", "test-flight-key")
    monkeypatch.setattr(service.httpx, "AsyncClient", DummyClient)
    DummyClient.payload = {
        "data": [
            {
                "flight_status": "active",
                "flight": {"iata": "AI123"},
                "departure": {
                    "airport": "Chennai International",
                    "delay": 16,
                    "scheduled": "2027-01-10T08:00:00+05:30",
                    "estimated": "2027-01-10T08:16:00+05:30",
                },
                "arrival": {"airport": "Delhi", "delay": 12},
            }
        ]
    }

    result = await service.fetch_live_transport_status(
        "flight", "AI123", date(2027, 1, 10)
    )

    assert DummyClient.requested_url.startswith("https://")
    assert DummyClient.requested_params["flight_iata"] == "AI123"
    assert DummyClient.requested_params["flight_date"] == "2027-01-10"
    assert result.delay_minutes == 16
    assert result.status == "active"
    assert result.origin == "Chennai International"


@pytest.mark.asyncio
async def test_train_status_reads_current_station_and_delay(monkeypatch):
    monkeypatch.setattr(service.settings, "INDIAN_RAIL_API_KEY", "test-train-key")
    monkeypatch.setattr(service.settings, "INDIAN_RAIL_API_BASE_URL", "https://rail.example/api/v2")
    monkeypatch.setattr(service.httpx, "AsyncClient", DummyClient)
    DummyClient.payload = {
        "ResponseCode": "200",
        "Message": "SUCCESS",
        "CurrentPosition": "Near Tambaram",
        "CurrentStation": {
            "StationName": "Tambaram",
            "DelayInArrival": "18 M",
            "DelayInDeparture": "16 M",
            "ScheduleDeparture": "10:00AM",
            "ActualDeparture": "10:16AM",
        },
        "TrainRoute": [
            {"StationName": "Chennai Egmore"},
            {"StationName": "Coimbatore"},
        ],
    }

    result = await service.fetch_live_transport_status(
        "train", "12631", date(2027, 1, 10)
    )

    assert DummyClient.requested_url == (
        "https://rail.example/api/v2/livetrainstatus/apikey/test-train-key/"
        "trainnumber/12631/date/20270110/"
    )
    assert result.status == "Running"
    assert result.delay_minutes == 18
    assert result.current_location == "Tambaram"
    assert result.origin == "Chennai Egmore"
    assert result.destination == "Coimbatore"
