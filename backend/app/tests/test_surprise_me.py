import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_surprise_me(auth_client: AsyncClient) -> None:
    resp = await auth_client.post(
        "/api/trips/surprise-me",
        json={"budget": 1500, "interests": ["food"]},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "destination" in body and isinstance(body["destination"], str)
    assert "reason" in body
