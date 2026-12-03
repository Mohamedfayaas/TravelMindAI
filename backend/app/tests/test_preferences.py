import pytest


@pytest.mark.asyncio
async def test_preferences_save_and_return_personalization_options(auth_client):
    payload = {
        "experience_preferences": ["local_food", "hidden_gems", "nature"],
        "accessibility_needs": ["low_walking", "step_free"],
        "preferred_transport": "public_transit",
        "sustainability_priority": True,
    }

    updated = await auth_client.put("/api/user/preferences", json=payload)
    assert updated.status_code == 200
    assert updated.json()["experience_preferences"] == payload["experience_preferences"]
    assert updated.json()["accessibility_needs"] == payload["accessibility_needs"]
    assert updated.json()["preferred_transport"] == "public_transit"
    assert updated.json()["sustainability_priority"] is True

    fetched = await auth_client.get("/api/user/preferences")
    assert fetched.status_code == 200
    assert fetched.json()["experience_preferences"] == payload["experience_preferences"]
    assert fetched.json()["accessibility_needs"] == payload["accessibility_needs"]
    assert fetched.json()["sustainability_priority"] is True


@pytest.mark.asyncio
async def test_preferences_reject_unknown_personalization_values(auth_client):
    response = await auth_client.put(
        "/api/user/preferences",
        json={"preferred_transport": "teleporter"},
    )

    assert response.status_code == 422
