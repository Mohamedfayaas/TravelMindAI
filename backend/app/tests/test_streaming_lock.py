import asyncio
from datetime import date
from threading import Event

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import create_access_token
from app.db.base import AsyncSessionLocal
from app.main import app
from app.models.trip import Trip, TripStatus
from app.models.user import User
from app.services.streaming_service import StreamingItineraryService


@pytest.mark.asyncio
async def test_trip_insert_does_not_hold_sqlite_write_lock_during_stream(monkeypatch, db):
    monkeypatch.setattr(settings, "OPENAI_API_KEY", None)
    user = User(email="lock-test@example.com", hashed_password="not-a-real-password")
    db.add(user)
    await db.commit()
    await db.refresh(user)

    stream_started = Event()
    continue_stream = Event()

    async def paused_stream(self, **kwargs):
        stream_started.set()
        await asyncio.to_thread(continue_stream.wait, 5)
        yield {
            "type": "day",
            "day_number": 1,
            "day": {
                "day": 1,
                "title": "Test day",
                "activities": [],
                "estimated_cost": 0,
                "meals": {},
                "location": None,
            },
        }
        yield {
            "type": "complete",
            "tokens_used": None,
            "input_tokens": None,
            "output_tokens": None,
        }

    monkeypatch.setattr(
        StreamingItineraryService,
        "stream_itinerary_generation",
        paused_stream,
    )
    token = create_access_token(subject=user.id)
    client = TestClient(app)
    result: dict[str, int] = {}

    def generate_trip_over_websocket():
        with client.websocket_connect(
            f"/api/trips/generate-stream?token={token}"
        ) as websocket:
            websocket.send_json(
                {
                    "destination": "Madurai",
                    "start_date": "2026-12-01",
                    "end_date": "2026-12-01",
                    "budget": 10000,
                    "interests": ["culture"],
                    "travelers": 2,
                }
            )
            result["day"] = websocket.receive_json()["day_number"]
            result["complete"] = websocket.receive_json()["type"] == "complete"

    generation = asyncio.create_task(asyncio.to_thread(generate_trip_over_websocket))

    try:
        assert await asyncio.to_thread(stream_started.wait, 5)
        async with AsyncSessionLocal() as second_session:
            concurrent_trip = Trip(
                user_id=user.id,
                destination="Coimbatore",
                start_date=date(2026, 12, 1),
                end_date=date(2026, 12, 2),
                budget=10000,
                interests=["food"],
                travelers=2,
                status=TripStatus.generating,
            )
            second_session.add(concurrent_trip)
            await second_session.commit()
            assert concurrent_trip.id is not None
    finally:
        continue_stream.set()
        await generation

    assert result == {"day": 1, "complete": True}
