from datetime import date
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trip import Trip, TripStatus
from app.models.user import User
from app.models.push_subscription import PushSubscription
from app.models.transport_status import TransportStatusTracker
from app.schemas.transport_status import TransportTrackerCreate
from app.services.transport_status_service import LiveTransportStatus


@pytest.mark.parametrize(
    ("mode", "identifier", "normalized"),
    [
        ("flight", " ai 123 ", "AI123"),
        ("train", "12631", "12631"),
    ],
)
def test_tracker_request_normalizes_public_transport_codes(mode, identifier, normalized):
    request = TransportTrackerCreate(
        mode=mode,
        identifier=identifier,
        travel_date=date(2027, 1, 10),
    )
    assert request.identifier == normalized


@pytest.mark.parametrize(
    ("mode", "identifier"),
    [("flight", "not-a-flight"), ("train", "1234")],
)
def test_tracker_request_rejects_invalid_transport_codes(mode, identifier):
    with pytest.raises(ValueError):
        TransportTrackerCreate(
            mode=mode,
            identifier=identifier,
            travel_date=date(2027, 1, 10),
        )


async def _create_trip_for_user(db: AsyncSession) -> Trip:
    user_result = await db.execute(select(User).where(User.email == "test@example.com"))
    user = user_result.scalar_one_or_none()
    if user is None:
        from app.core.security import hash_password

        user = User(email="test@example.com", hashed_password=hash_password("testpass123"))
        db.add(user)
        await db.flush()
    trip = Trip(
        user_id=user.id,
        destination="Chennai",
        start_date=date(2027, 1, 10),
        end_date=date(2027, 1, 12),
        budget=10000,
        interests=[],
        travelers=1,
        status=TripStatus.completed,
    )
    db.add(trip)
    await db.commit()
    await db.refresh(trip)
    return trip


@pytest.mark.asyncio
async def test_transport_tracker_create_requires_provider_for_live_status(
    auth_client: AsyncClient, db: AsyncSession, monkeypatch
):
    import app.services.transport_status_service as service

    monkeypatch.setattr(service.settings, "AVIATIONSTACK_API_KEY", None)
    trip = await _create_trip_for_user(db)
    response = await auth_client.post(
        f"/api/trips/{trip.id}/transport-status",
        json={
            "mode": "flight",
            "identifier": "ai 123",
            "travel_date": "2027-01-10",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["identifier"] == "AI123"
    assert response.json()["provider_configured"] is False

    refresh = await auth_client.post(
        f"/api/trips/{trip.id}/transport-status/{response.json()['id']}/refresh"
    )
    assert refresh.status_code == 503
    assert "Aviationstack API key" in refresh.json()["detail"]


@pytest.mark.asyncio
async def test_transport_refresh_emits_one_alert_per_delay_threshold(
    auth_client: AsyncClient, db: AsyncSession
):
    trip = await _create_trip_for_user(db)
    created = await auth_client.post(
        f"/api/trips/{trip.id}/transport-status",
        json={
            "mode": "train",
            "identifier": "12631",
            "travel_date": "2027-01-10",
        },
    )
    tracker_id = created.json()["id"]
    live_status = LiveTransportStatus(
        status="Running",
        delay_minutes=20,
        current_location="Tambaram",
        origin="Chennai",
        destination="Coimbatore",
        scheduled_departure="10:00AM",
        estimated_departure="10:20AM",
        scheduled_arrival=None,
        estimated_arrival=None,
        provider_name="Indian Rail API",
    )
    with patch(
        "app.api.routes.trip_tools.fetch_live_transport_status",
        new=AsyncMock(return_value=live_status),
    ) as fetch_status:
        first = await auth_client.post(
            f"/api/trips/{trip.id}/transport-status/{tracker_id}/refresh"
        )
        second = await auth_client.post(
            f"/api/trips/{trip.id}/transport-status/{tracker_id}/refresh"
        )

    assert first.status_code == 200, first.text
    assert first.json()["alert_triggered"] is True
    assert first.json()["delay_minutes"] == 20
    assert first.json()["current_location"] == "Tambaram"
    assert second.status_code == 200, second.text
    assert second.json()["alert_triggered"] is False
    assert fetch_status.await_count == 2


@pytest.mark.asyncio
async def test_transport_tracker_routes_require_authentication(client: AsyncClient):
    response = await client.get("/api/trips/1/transport-status")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_background_monitor_pushes_new_delay_alert_once(
    db: AsyncSession, monkeypatch
):
    import app.services.transport_status_monitor as monitor
    import app.services.transport_status_service as provider_service

    monkeypatch.setattr(provider_service.settings, "INDIAN_RAIL_API_KEY", "test-rail-key")
    monkeypatch.setattr(monitor, "push_notifications_configured", lambda: True)
    trip = await _create_trip_for_user(db)
    tracker = TransportStatusTracker(
        trip_id=trip.id,
        mode="train",
        identifier="12631",
        travel_date=date.today(),
        alert_enabled=True,
    )
    subscription = PushSubscription(
        user_id=trip.user_id,
        endpoint="https://push.example.test/subscription",
        p256dh="test-p256dh",
        auth="test-auth",
    )
    db.add_all([tracker, subscription])
    await db.commit()
    await db.refresh(tracker)

    live_status = LiveTransportStatus(
        status="Running",
        delay_minutes=20,
        current_location="Tambaram",
        origin="Chennai",
        destination="Coimbatore",
        scheduled_departure="10:00AM",
        estimated_departure="10:20AM",
        scheduled_arrival=None,
        estimated_arrival=None,
        provider_name="Indian Rail API",
    )
    monkeypatch.setattr(
        monitor,
        "fetch_live_transport_status",
        AsyncMock(return_value=live_status),
    )
    send_push = AsyncMock(return_value=True)
    monkeypatch.setattr(monitor, "send_push_notification", send_push)

    await monitor.refresh_due_transport_statuses()
    await monitor.refresh_due_transport_statuses()
    await db.refresh(tracker)

    assert tracker.status == "Running"
    assert tracker.last_alert_key == "delay:15"
    assert send_push.await_count == 1
    assert send_push.await_args.args[1]["body"] == "Train 12631 is delayed by 20 minutes."


@pytest.mark.asyncio
async def test_push_subscription_can_be_enabled_and_removed(
    auth_client: AsyncClient, monkeypatch
):
    import app.services.push_notification_service as push_service

    monkeypatch.setattr(push_service.settings, "PUSH_VAPID_PUBLIC_KEY", "test-public-key")
    monkeypatch.setattr(push_service.settings, "PUSH_VAPID_PRIVATE_KEY", "test-private-key")
    monkeypatch.setattr(push_service.settings, "PUSH_VAPID_CLAIM_EMAIL", "mailto:test@example.com")

    key_response = await auth_client.get("/api/notifications/push/vapid-public-key")
    assert key_response.status_code == 200
    assert key_response.json() == {"public_key": "test-public-key"}

    payload = {
        "endpoint": "https://push.example.test/subscription",
        "keys": {"p256dh": "test-p256dh", "auth": "test-auth"},
    }
    subscribe_response = await auth_client.post(
        "/api/notifications/push/subscriptions",
        json=payload,
    )
    assert subscribe_response.status_code == 201
    assert subscribe_response.json() == {"subscribed": True}

    remove_response = await auth_client.request(
        "DELETE",
        "/api/notifications/push/subscriptions",
        json={"endpoint": payload["endpoint"]},
    )
    assert remove_response.status_code == 204


@pytest.mark.asyncio
async def test_push_subscription_rejects_non_https_endpoint(
    auth_client: AsyncClient, monkeypatch
):
    import app.services.push_notification_service as push_service

    monkeypatch.setattr(push_service.settings, "PUSH_VAPID_PUBLIC_KEY", "test-public-key")
    monkeypatch.setattr(push_service.settings, "PUSH_VAPID_PRIVATE_KEY", "test-private-key")
    monkeypatch.setattr(push_service.settings, "PUSH_VAPID_CLAIM_EMAIL", "mailto:test@example.com")

    response = await auth_client.post(
        "/api/notifications/push/subscriptions",
        json={
            "endpoint": "http://push.example.test/subscription",
            "keys": {"p256dh": "test-p256dh", "auth": "test-auth"},
        },
    )

    assert response.status_code == 422
