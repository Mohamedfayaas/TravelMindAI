import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_multi_city_legs(auth_client: AsyncClient) -> None:
    create_trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "Barcelona, Spain",
            "start_date": "2025-11-01",
            "end_date": "2025-11-10",
            "budget": 4000,
            "interests": ["culture"],
            "travelers": 2,
        },
    )
    assert create_trip_resp.status_code == 201, create_trip_resp.text
    trip = create_trip_resp.json()

    leg1 = {
        "city_name": "Barcelona",
        "leg_order": 1,
        "arrival_date": "2025-11-01",
        "departure_date": "2025-11-04",
        "transit_notes": "Arrive and settle",
    }
    leg2 = {
        "city_name": "Madrid",
        "leg_order": 2,
        "arrival_date": "2025-11-05",
        "departure_date": "2025-11-10",
        "transit_notes": "Train to Madrid",
    }

    r1 = await auth_client.post(f"/api/trips/{trip['id']}/legs", json=leg1)
    assert r1.status_code == 200, r1.text
    r2 = await auth_client.post(f"/api/trips/{trip['id']}/legs", json=leg2)
    assert r2.status_code == 200, r2.text

    listr = await auth_client.get(f"/api/trips/{trip['id']}/legs")
    assert listr.status_code == 200, listr.text
    body = listr.json()
    assert isinstance(body, list)
    assert len(body) == 2
    assert body[0]["city_name"] == "Barcelona"
    assert body[1]["city_name"] == "Madrid"
