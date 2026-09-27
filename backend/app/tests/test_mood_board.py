import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_mood_board_returns_images(auth_client: AsyncClient) -> None:
    create_trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "Paris, France",
            "start_date": "2025-09-01",
            "end_date": "2025-09-03",
            "budget": 3200,
            "interests": ["culture"],
            "travelers": 2,
        },
    )
    assert create_trip_resp.status_code == 201, create_trip_resp.text
    trip = create_trip_resp.json()

    resp = await auth_client.get(f"/api/trips/{trip['id']}/mood-board")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert isinstance(body.get("images"), list)
    assert len(body["images"]) >= 1
