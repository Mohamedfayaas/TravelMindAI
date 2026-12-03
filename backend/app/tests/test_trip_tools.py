from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient

from app.schemas.ai import AIItineraryResponse
from app.services.risk_analysis_service import RiskAnalysisService


def make_mock_itinerary_response() -> AIItineraryResponse:
    return AIItineraryResponse.model_validate({
        "days": [
            {
                "day": 1,
                "title": "Arrival day",
                "activities": [
                    {
                        "id": "activity-1-0",
                        "time": "09:00",
                        "title": "City walk",
                        "description": "Explore the city.",
                        "type": "sightseeing",
                        "cost": 0,
                        "location": {"lat": 51.5074, "lng": -0.1278, "name": "City Center"},
                        "duration": "2 hours",
                    },
                    {
                        "id": "activity-1-1",
                        "time": "12:00",
                        "title": "Lunch at local cafe",
                        "description": "Enjoy a local meal.",
                        "type": "food",
                        "cost": 20,
                        "location": {"lat": 51.5074, "lng": -0.1278, "name": "Cafe"},
                        "duration": "1.5 hours",
                    }
                ],
                "estimated_cost": 40,
                "meals": {"breakfast": "Hotel breakfast", "lunch": "Cafe lunch", "dinner": "Restaurant"},
                "location": {"lat": 51.5074, "lng": -0.1278, "name": "London"},
            }
        ],
    })


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_risk_analysis_endpoint(mock_trip_generate, auth_client: AsyncClient):
    mock_trip_generate.return_value = make_mock_itinerary_response()

    trip_payload = {
        "destination": "London, United Kingdom",
        "start_date": "2026-10-01",
        "end_date": "2026-10-05",
        "budget": 1500,
        "interests": ["culture"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201, trip_resp.text
    trip_id = trip_resp.json()["id"]

    risk_resp = await auth_client.get(f"/api/trips/{trip_id}/risk-analysis")
    assert risk_resp.status_code == 200, risk_resp.text
    body = risk_resp.json()
    assert isinstance(body["risk_score"], int)
    assert body["risk_level"] in {"Low", "Moderate", "High"}
    assert body["safety_meter"] == 100 - body["risk_score"]
    assert body["emergency_contacts"]["police"].startswith("+") or body["emergency_contacts"]["police"] == "112"
    # Check new weather/air quality fields
    assert "weather_risk_score" in body
    assert "air_quality_index" in body
    assert "weather_alerts" in body
    assert "air_quality_alerts" in body


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
@patch("app.services.risk_analysis_service.get_current_weather", new_callable=AsyncMock)
@patch("app.services.risk_analysis_service.get_air_quality", new_callable=AsyncMock)
async def test_risk_analysis_with_extreme_weather(
    mock_aq, mock_weather, mock_trip_generate, auth_client: AsyncClient
):
    """Test risk analysis with extreme weather conditions."""
    mock_trip_generate.return_value = make_mock_itinerary_response()
    
    # Mock extreme weather
    mock_weather.return_value = {
        "normalized": {
            "temp_c": -25,
            "wind_speed_m_s": 12,
            "description": "Extreme cold",
        },
        "raw": {}
    }
    
    # Mock poor air quality
    mock_aq.return_value = {
        "normalized": {
            "aqi": 250,  # Very unhealthy
            "pm25": 45,
            "o3": None,
        },
        "raw": {}
    }

    trip_payload = {
        "destination": "Moscow, Russia",
        "start_date": "2026-01-01",
        "end_date": "2026-01-05",
        "budget": 2000,
        "interests": ["culture"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201
    trip_id = trip_resp.json()["id"]

    risk_resp = await auth_client.get(f"/api/trips/{trip_id}/risk-analysis")
    assert risk_resp.status_code == 200, risk_resp.text
    body = risk_resp.json()
    
    # Should have elevated risk due to weather
    assert body["risk_score"] >= 30
    assert len(body["weather_alerts"]) > 0
    assert len(body["air_quality_alerts"]) > 0
    assert any("temperature" in alert.lower() for alert in body["weather_alerts"])
    assert any("unhealthy" in alert.lower() for alert in body["air_quality_alerts"])


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
@patch("app.services.risk_analysis_service.get_current_weather", new_callable=AsyncMock)
@patch("app.services.risk_analysis_service.get_air_quality", new_callable=AsyncMock)
async def test_risk_analysis_with_good_conditions(
    mock_aq, mock_weather, mock_trip_generate, auth_client: AsyncClient
):
    """Test risk analysis with good weather and air quality."""
    mock_trip_generate.return_value = make_mock_itinerary_response()
    
    # Mock good weather
    mock_weather.return_value = {
        "normalized": {
            "temp_c": 22,
            "wind_speed_m_s": 5,
            "description": "Clear and pleasant",
        },
        "raw": {}
    }
    
    # Mock good air quality
    mock_aq.return_value = {
        "normalized": {
            "aqi": 35,  # Good
            "pm25": 10,
            "o3": None,
        },
        "raw": {}
    }

    trip_payload = {
        "destination": "Paris, France",
        "start_date": "2026-06-01",
        "end_date": "2026-06-05",
        "budget": 1500,
        "interests": ["culture"],
        "travelers": 2,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201
    trip_id = trip_resp.json()["id"]

    risk_resp = await auth_client.get(f"/api/trips/{trip_id}/risk-analysis")
    assert risk_resp.status_code == 200, risk_resp.text
    body = risk_resp.json()
    
    # Should have lower risk with good conditions
    assert len(body["weather_alerts"]) == 0
    assert len(body["air_quality_alerts"]) == 0
    assert body["air_quality_index"] == 35


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
@patch("app.services.risk_analysis_service.get_current_weather", new_callable=AsyncMock)
async def test_risk_analysis_weather_api_failure(
    mock_weather, mock_trip_generate, auth_client: AsyncClient
):
    """Test risk analysis gracefully handles weather API failures."""
    mock_trip_generate.return_value = make_mock_itinerary_response()
    
    # Mock API failure
    mock_weather.side_effect = Exception("Weather API unavailable")

    trip_payload = {
        "destination": "Tokyo, Japan",
        "start_date": "2026-05-01",
        "end_date": "2026-05-05",
        "budget": 2500,
        "interests": ["culture", "food"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201
    trip_id = trip_resp.json()["id"]

    # Should still return risk analysis even if weather API fails
    risk_resp = await auth_client.get(f"/api/trips/{trip_id}/risk-analysis")
    assert risk_resp.status_code == 200, risk_resp.text
    body = risk_resp.json()
    
    # Should have base risk but minimal weather risk
    assert "risk_score" in body
    assert "weather_alerts" in body


@pytest.mark.asyncio
async def test_risk_analysis_no_auth(client: AsyncClient):
    """Test risk analysis requires authentication."""
    risk_resp = await client.get("/api/trips/1/risk-analysis")
    assert risk_resp.status_code == 401


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_risk_analysis_not_owner(mock_trip_generate, auth_client: AsyncClient):
    """Test risk analysis trip not found error."""
    mock_trip_generate.return_value = make_mock_itinerary_response()

    trip_payload = {
        "destination": "Tokyo, Japan",
        "start_date": "2026-05-01",
        "end_date": "2026-05-05",
        "budget": 2500,
        "interests": ["culture"],
        "travelers": 1,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    trip_id = trip_resp.json()["id"]

    # Try to access trip that doesn't exist with authenticated user
    risk_resp = await auth_client.get(f"/api/trips/{trip_id + 9999}/risk-analysis")
    assert risk_resp.status_code == 403  # Not found/not authorized


@pytest.mark.asyncio
async def test_trip_tools_endpoints_return_data(auth_client: AsyncClient) -> None:
    trip_payload = {
        "destination": "Paris, France",
        "start_date": "2025-09-01",
        "end_date": "2025-09-03",
        "budget": 3200,
        "interests": ["culture"],
        "travelers": 2,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201, trip_resp.text
    trip_id = trip_resp.json()["id"]

    booking_resp = await auth_client.get(
        f"/api/trips/{trip_id}/booking-links",
        params={"origin": "London"},
    )
    assert booking_resp.status_code == 200, booking_resp.text
    booking_links = booking_resp.json()
    assert booking_links["destination"] == "Paris, France"
    assert booking_links["start_date"] == "2025-09-01"
    assert booking_links["end_date"] == "2025-09-03"
    assert booking_links["travelers"] == 2
    flight_query = parse_qs(urlparse(booking_links["flights"]).query)["q"][0]
    assert "from London to Paris, France" in flight_query
    assert "2025-09-01" in flight_query
    assert "2025-09-03" in flight_query
    assert urlparse(booking_links["trains"]).netloc == "www.irctc.co.in"
    assert urlparse(booking_links["buses"]).netloc == "www.redbus.in"
    hotel_query = parse_qs(urlparse(booking_links["hotels"]).query)
    assert hotel_query["ss"] == ["Paris, France"]
    assert hotel_query["checkin_year"] == ["2025"]
    assert hotel_query["checkout_year"] == ["2025"]
    assert hotel_query["group_adults"] == ["2"]
    klook_url = booking_links["sightseeing"]
    assert urlparse(klook_url).netloc == "www.klook.com"
    assert parse_qs(urlparse(klook_url).query)["query"] == ["Paris, France activities"]

    pdf_resp = await auth_client.get(f"/api/trips/{trip_id}/export-pdf")
    assert pdf_resp.status_code == 200, pdf_resp.text
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")
    assert "attachment;" in pdf_resp.headers["content-disposition"]

    events_resp = await auth_client.get(f"/api/trips/{trip_id}/local-events")
    assert events_resp.status_code == 200, events_resp.text
    assert isinstance(events_resp.json()["events"], list)

    emergency_resp = await auth_client.get(f"/api/trips/{trip_id}/emergency-info")
    assert emergency_resp.status_code == 200, emergency_resp.text
    assert emergency_resp.json()["police"]


@pytest.mark.asyncio
async def test_booking_status_is_user_reported_and_persisted(auth_client: AsyncClient) -> None:
    trip_payload = {
        "destination": "Paris, France",
        "start_date": "2026-12-01",
        "end_date": "2026-12-03",
        "budget": 3200,
        "interests": ["culture"],
        "travelers": 2,
    }
    trip_resp = await auth_client.post("/api/trips/generate", json=trip_payload)
    assert trip_resp.status_code == 201, trip_resp.text
    trip_id = trip_resp.json()["id"]

    initial = await auth_client.get(f"/api/trips/{trip_id}/booking-status")
    assert initial.status_code == 200
    assert initial.json() == []

    pending = await auth_client.put(
        f"/api/trips/{trip_id}/booking-status/hotels",
        json={"status": "pending", "note": "User-reported; awaiting provider confirmation"},
    )
    assert pending.status_code == 200, pending.text
    assert pending.json()["status"] == "pending"
    assert pending.json()["note"].startswith("User-reported")

    confirmed = await auth_client.put(
        f"/api/trips/{trip_id}/booking-status/hotels",
        json={"status": "confirmed", "note": "User marked confirmed"},
    )
    assert confirmed.status_code == 200, confirmed.text

    persisted = await auth_client.get(f"/api/trips/{trip_id}/booking-status")
    assert persisted.status_code == 200
    assert len(persisted.json()) == 1
    assert persisted.json()[0]["provider"] == "hotels"
    assert persisted.json()[0]["status"] == "confirmed"


@pytest.mark.asyncio
async def test_booking_status_requires_authentication(client: AsyncClient) -> None:
    response = await client.get("/api/trips/1/booking-status")
    assert response.status_code == 401


@pytest.mark.asyncio
@patch("app.api.routes.trip_tools.get_nearby_activities", new_callable=AsyncMock)
async def test_local_activity_includes_klook_search(mock_activities, auth_client: AsyncClient) -> None:
    mock_activities.return_value = [
        {
            "id": "meenakshi-temple",
            "name": "Meenakshi Amman Temple",
            "category": "attraction",
            "lat": 9.9195,
            "lon": 78.1193,
            "distance_meters": 0,
            "opening_hours": None,
            "website": None,
            "map_url": "https://www.openstreetmap.org/",
            "source": "OpenStreetMap",
        }
    ]
    trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "Madurai, Tamil Nadu, India",
            "start_date": "2026-12-01",
            "end_date": "2026-12-02",
            "budget": 10000,
            "interests": ["culture"],
            "travelers": 2,
        },
    )
    assert trip_resp.status_code == 201, trip_resp.text

    response = await auth_client.get(f"/api/trips/{trip_resp.json()['id']}/local-activities")

    assert response.status_code == 200, response.text
    activity = response.json()["activities"][0]
    assert activity["lat"] == 9.9195
    assert activity["lon"] == 78.1193
    assert "fee" in activity
    assert "charge" in activity
    assert "checked_at" in activity
    assert parse_qs(urlparse(activity["klook_url"]).query)["query"] == [
        "Meenakshi Amman Temple Madurai, Tamil Nadu, India"
    ]


@pytest.mark.asyncio
@patch("app.api.routes.trip_tools.get_driving_route", new_callable=AsyncMock)
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
async def test_route_estimates_use_mapped_itinerary_stops(
    mock_trip_generate, mock_get_route, auth_client: AsyncClient
) -> None:
    mock_trip_generate.return_value = make_mock_itinerary_response()
    mock_get_route.return_value = {
        "distance_meters": 2400,
        "duration_seconds": 720,
        "legs": [
            {
                "origin": "City Center",
                "destination": "Cafe",
                "distance_meters": 2400,
                "duration_seconds": 720,
            }
        ],
    }
    trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "London, United Kingdom",
            "start_date": "2026-10-01",
            "end_date": "2026-10-02",
            "budget": 1500,
            "interests": ["culture"],
            "travelers": 1,
        },
    )
    assert trip_resp.status_code == 201, trip_resp.text

    response = await auth_client.get(
        f"/api/trips/{trip_resp.json()['id']}/route-estimates"
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"] == "OSRM"
    assert body["includes_live_traffic"] is False
    assert body["days"][0]["distance_meters"] == 2400
    assert body["days"][0]["recommended_duration_seconds"] == 900
    assert body["days"][0]["legs"][0]["origin"] == "City Center"
    assert "google.com/maps/dir/" in body["days"][0]["google_maps_url"]
    mock_get_route.assert_awaited_once()


@pytest.mark.asyncio
@patch("app.api.routes.trips.AIService.generate_itinerary", new_callable=AsyncMock)
@patch("app.services.risk_analysis_service.get_current_weather", new_callable=AsyncMock)
@patch("app.services.risk_analysis_service.get_forecast", new_callable=AsyncMock)
@patch("app.services.risk_analysis_service.get_air_quality", new_callable=AsyncMock)
async def test_risk_analysis_flags_heavy_rain_on_trip_date(
    mock_air_quality, mock_forecast, mock_weather, mock_trip_generate, auth_client: AsyncClient
) -> None:
    trip_start = date.today() + timedelta(days=1)
    trip_end = trip_start + timedelta(days=1)
    mock_trip_generate.return_value = make_mock_itinerary_response()
    mock_weather.return_value = {"normalized": {"temp_c": 22, "wind_speed_m_s": 3}, "raw": {}}
    mock_forecast.return_value = {
        "normalized": [
            {"date": trip_start.isoformat(), "precipitation_mm": 18},
            {"date": trip_end.isoformat(), "precipitation_mm": 0},
        ],
        "raw": {},
    }
    mock_air_quality.return_value = {"normalized": {"aqi": 30, "pm25": 8}, "raw": {}}

    trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "London, United Kingdom",
            "start_date": trip_start.isoformat(),
            "end_date": trip_end.isoformat(),
            "budget": 1500,
            "interests": ["culture"],
            "travelers": 1,
        },
    )
    assert trip_resp.status_code == 201, trip_resp.text

    response = await auth_client.get(
        f"/api/trips/{trip_resp.json()['id']}/risk-analysis"
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["weather_forecast_alerts"]) == 1
    assert trip_start.isoformat() in body["weather_forecast_alerts"][0]
    assert body["weather_risk_score"] >= 5
    mock_forecast.assert_awaited_once()


def test_risk_analysis_service_adds_health_alert_actions():
    service = RiskAnalysisService()
    trip = type("Trip", (), {"destination": "Paris, France", "start_date": None, "end_date": None, "budget": 2000, "travelers": 1, "interests": ["culture"]})()
    result = service.analyze_trip_risk(trip)
    assert any("advisories" in action.lower() or "documents" in action.lower() for action in result["suggested_actions"])


@pytest.mark.asyncio
async def test_risk_analysis_destination_coordinates():
    """Test coordinate extraction for known destinations."""
    service = RiskAnalysisService()
    
    # Test known cities
    lat, lon = service._get_destination_coordinates("London, UK")
    assert lat == 51.5074
    assert lon == -0.1278
    
    lat, lon = service._get_destination_coordinates("Paris, France")
    assert lat == 48.8566
    assert lon == 2.3522
    
    # Test unknown city
    lat, lon = service._get_destination_coordinates("Unknown City, Country")
    assert lat is None
    assert lon is None


@pytest.mark.asyncio
async def test_risk_analysis_high_risk_destination():
    """Test risk analysis for high-risk destination."""
    service = RiskAnalysisService()
    trip = type("Trip", (), {
        "destination": "Damascus, Syria",
        "start_date": None,
        "end_date": None,
        "budget": 1000,
        "travelers": 1,
        "interests": []
    })()
    
    result = service.analyze_trip_risk(trip)
    
    # Should have high risk due to destination
    assert result["risk_score"] > 60
    assert result["risk_level"] == "High"
    assert any("Syria" in factor for factor in result["risk_factors"])
