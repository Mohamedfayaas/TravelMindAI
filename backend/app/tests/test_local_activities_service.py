import httpx
import pytest
from unittest.mock import AsyncMock, patch

from app.services.local_activities_service import get_nearby_activities


@pytest.mark.asyncio
@patch("app.services.local_activities_service.geocode", new_callable=AsyncMock)
async def test_nearby_activities_fall_back_when_overpass_mirrors_are_unavailable(
    mock_geocode,
):
    mock_geocode.return_value = {"normalized": {"lat": 13.08, "lon": 80.27}}
    requests = []

    def handle_request(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) < 3:
            return httpx.Response(502)
        return httpx.Response(200, json={"elements": []})

    async_client_type = httpx.AsyncClient

    def make_client(**kwargs):
        return async_client_type(
            transport=httpx.MockTransport(handle_request),
            **kwargs,
        )

    with patch(
        "app.services.local_activities_service.httpx.AsyncClient",
        side_effect=make_client,
    ):
        activities = await get_nearby_activities("Chennai")

    assert activities == []
    assert len(requests) == 3


@pytest.mark.asyncio
@patch("app.services.local_activities_service.geocode", new_callable=AsyncMock)
async def test_nearby_activities_prioritize_landmarks_in_dense_destinations(mock_geocode):
    mock_geocode.return_value = {"normalized": {"lat": 48.8566, "lon": 2.3522}}
    elements = [
        {
            "type": "node",
            "id": index,
            "lat": 48.8566,
            "lon": 2.3522,
            "tags": {"name": f"Cafe {index}", "amenity": "cafe"},
        }
        for index in range(35)
    ]
    elements.extend(
        {
            "type": "node",
            "id": 100 + index,
            "lat": 48.86 + index / 1000,
            "lon": 2.35 + index / 1000,
            "tags": {"name": f"Landmark {index}", "tourism": "attraction"},
        }
        for index in range(5)
    )
    async_client_type = httpx.AsyncClient

    def make_client(**kwargs):
        return async_client_type(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"elements": elements})
            ),
            **kwargs,
        )

    with patch(
        "app.services.local_activities_service.httpx.AsyncClient",
        side_effect=make_client,
    ):
        activities = await get_nearby_activities("Paris, France")

    assert len(activities) == 23
    assert [activity["name"] for activity in activities[:5]] == [
        f"Landmark {index}" for index in range(5)
    ]
    assert len([activity for activity in activities if activity["category"] == "Cafe"]) == 18


@pytest.mark.asyncio
@patch("app.services.local_activities_service.geocode", new_callable=AsyncMock)
async def test_nearby_activities_include_only_listed_address_and_venue_facts(mock_geocode):
    mock_geocode.return_value = {"normalized": {"lat": 8.7285, "lon": 77.6890}}
    elements = [
        {
            "type": "way",
            "id": 123,
            "center": {"lat": 8.7285, "lon": 77.6890},
            "tags": {
                "name": "Nellaiappar Temple",
                "amenity": "place_of_worship",
                "addr:street": "East Car Street",
                "addr:city": "Tirunelveli",
                "opening_hours": "Mo-Su 06:00-21:00",
                "fee": "no",
            },
        }
    ]
    async_client_type = httpx.AsyncClient

    def make_client(**kwargs):
        return async_client_type(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"elements": elements})
            ),
            **kwargs,
        )

    with patch(
        "app.services.local_activities_service.httpx.AsyncClient",
        side_effect=make_client,
    ):
        activities = await get_nearby_activities("Tirunelveli")

    assert activities[0]["address"] == "East Car Street, Tirunelveli"
    assert activities[0]["opening_hours"] == "Mo-Su 06:00-21:00"
    assert activities[0]["fee"] == "no"
