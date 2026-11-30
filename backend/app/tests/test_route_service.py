import pytest

from app.services.route_service import (
    build_google_maps_directions_url,
    get_driving_route,
)


def test_google_maps_directions_include_intermediate_stops():
    url = build_google_maps_directions_url(
        [
            {"name": "Start", "lat": 9.9, "lon": 78.1},
            {"name": "Middle", "lat": 9.8, "lon": 78.2},
            {"name": "End", "lat": 9.7, "lon": 78.3},
        ]
    )

    assert "origin=9.9%2C78.1" in url
    assert "destination=9.7%2C78.3" in url
    assert "waypoints=9.8%2C78.2" in url


@pytest.mark.asyncio
async def test_route_estimate_rejects_invalid_coordinates_before_network_call():
    with pytest.raises(ValueError, match="invalid coordinates"):
        await get_driving_route(
            [
                {"name": "Start", "lat": 91, "lon": 78},
                {"name": "End", "lat": 9, "lon": 78},
            ]
        )
