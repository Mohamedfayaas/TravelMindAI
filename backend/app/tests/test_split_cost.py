import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_split_cost_even(auth_client: AsyncClient) -> None:
    create_trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "Lisbon, Portugal",
            "start_date": "2025-10-01",
            "end_date": "2025-10-05",
            "budget": 3000,
            "interests": ["food"],
            "travelers": 3,
        },
    )
    assert create_trip_resp.status_code == 201, create_trip_resp.text
    trip = create_trip_resp.json()

    resp = await auth_client.post(f"/api/trips/{trip['id']}/split-cost", json={"travelers": 3})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total"] == 3000
    assert body["per_person"] in (1000, 1000)
    assert isinstance(body.get("breakdown"), list)
    assert len(body["breakdown"]) == 3
