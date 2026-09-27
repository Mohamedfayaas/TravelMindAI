import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_day_feedback_crud_flow(auth_client: AsyncClient) -> None:
    create_trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "Lisbon, Portugal",
            "start_date": "2025-09-01",
            "end_date": "2025-09-03",
            "budget": 2800,
            "interests": ["food"],
            "travelers": 2,
        },
    )
    assert create_trip_resp.status_code == 201, create_trip_resp.text
    trip = create_trip_resp.json()
    day_id = trip["itinerary_days"][0]["id"]

    feedback_resp = await auth_client.post(
        f"/api/trips/{trip['id']}/days/{day_id}/feedback",
        json={"rating": "thumbs_up"},
    )
    assert feedback_resp.status_code == 201, feedback_resp.text
    assert feedback_resp.json()["feedback"]["rating"] == "thumbs_up"

    list_resp = await auth_client.get(f"/api/trips/{trip['id']}/feedback")
    assert list_resp.status_code == 200, list_resp.text
    assert len(list_resp.json()["feedbacks"]) == 1

    delete_resp = await auth_client.delete(
        f"/api/trips/{trip['id']}/days/{day_id}/feedback"
    )
    assert delete_resp.status_code == 204, delete_resp.text

    list_after_delete = await auth_client.get(f"/api/trips/{trip['id']}/feedback")
    assert list_after_delete.status_code == 200, list_after_delete.text
    assert list_after_delete.json()["feedbacks"] == []


@pytest.mark.asyncio
async def test_day_feedback_rejects_invalid_rating(auth_client: AsyncClient) -> None:
    create_trip_resp = await auth_client.post(
        "/api/trips/generate",
        json={
            "destination": "Copenhagen, Denmark",
            "start_date": "2025-10-01",
            "end_date": "2025-10-03",
            "budget": 3200,
            "interests": ["culture"],
            "travelers": 1,
        },
    )
    assert create_trip_resp.status_code == 201, create_trip_resp.text
    trip = create_trip_resp.json()
    day_id = trip["itinerary_days"][0]["id"]

    feedback_resp = await auth_client.post(
        f"/api/trips/{trip['id']}/days/{day_id}/feedback",
        json={"rating": "ok"},
    )
    assert feedback_resp.status_code == 422, feedback_resp.text
