from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.services import surprise_service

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


@pytest.mark.asyncio
@patch("app.api.routes.trip_tools.pick_surprise_destination", new_callable=AsyncMock)
async def test_surprise_me_passes_saved_profile_to_destination_picker(
    mock_pick_destination,
    auth_client: AsyncClient,
) -> None:
    mock_pick_destination.return_value = {
        "destination": "Kyoto, Japan",
        "reason": "Matches the saved travel profile",
    }
    preferences = {
        "experience_preferences": ["nature", "local_food"],
        "accessibility_needs": ["low_walking"],
        "preferred_transport": "public_transit",
        "sustainability_priority": True,
    }
    saved = await auth_client.put("/api/user/preferences", json=preferences)
    assert saved.status_code == 200

    response = await auth_client.post(
        "/api/trips/surprise-me",
        json={"budget": 1500, "interests": ["Food"]},
    )

    assert response.status_code == 200
    assert mock_pick_destination.await_args.kwargs["preferences"]["experience_preferences"] == [
        "nature",
        "local_food",
    ]
    assert mock_pick_destination.await_args.kwargs["preferences"]["accessibility_needs"] == [
        "low_walking",
    ]


@pytest.mark.asyncio
async def test_surprise_destination_uses_case_insensitive_and_saved_experience_preferences(monkeypatch):
    class AIWithoutKey:
        openai_client = None

    monkeypatch.setattr(surprise_service, "AIService", AIWithoutKey)
    monkeypatch.setattr(surprise_service.random, "choice", lambda options: options[0])

    result = await surprise_service.pick_surprise_destination(
        interests=["Food"],
        preferences={"experience_preferences": ["local_food"]},
    )

    assert result["destination"] == "Lyon, France"
    assert "local food" in result["reason"]
