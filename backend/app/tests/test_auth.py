"""Tests for authentication endpoints."""
from __future__ import annotations

from urllib.parse import parse_qs, urlparse
from datetime import date, datetime, timedelta, timezone

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from app.main import app
from app.tests.conftest import signup_verified
from app.db.base import AsyncSessionLocal
from app.models.trip import ItineraryDay, Trip
from app.models.user import User
from app.services.account_cleanup_service import purge_expired_account_deletions


@pytest_asyncio.fixture
async def client():
    """Create a test HTTP client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth_client(client):
    """Create an authenticated client with a valid JWT."""
    # Signup
    token = await signup_verified(client, "test@example.com", "testpass123")
    client.headers["Authorization"] = f"Bearer {token}"
    return client


# ── Signup ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_signup_success(client):
    resp = await client.post("/api/auth/signup", json={
        "email": "newuser@example.com",
        "password": "securepass",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" not in data
    assert data["debug_action_url"]


@pytest.mark.asyncio
async def test_signup_duplicate_email(client):
    # First signup
    resp = await client.post("/api/auth/signup", json={
        "email": "dup@example.com",
        "password": "pass12345",
    })
    assert resp.status_code == 201

    # Duplicate
    resp = await client.post("/api/auth/signup", json={
        "email": "dup@example.com",
        "password": "pass12345",
    })
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_signup_invalid_email(client):
    resp = await client.post("/api/auth/signup", json={
        "email": "not-an-email",
        "password": "pass123",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_signup_short_password(client):
    resp = await client.post("/api/auth/signup", json={
        "email": "short@example.com",
        "password": "ab",
    })
    assert resp.status_code == 422


# ── Login ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_success(client):
    # Create user first
    await signup_verified(client, "login@example.com", "mypassword")

    resp = await client.post("/api/auth/login", json={
        "email": "login@example.com",
        "password": "mypassword",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await signup_verified(client, "wrong@example.com", "correctpass")

    resp = await client.post("/api/auth/login", json={
        "email": "wrong@example.com",
        "password": "incorrect",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client):
    resp = await client.post("/api/auth/login", json={
        "email": "nobody@example.com",
        "password": "whatever",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_unverified_user_must_verify_before_login(client):
    signup = await client.post("/api/auth/signup", json={
        "email": "unverified@example.com",
        "password": "securepass123",
    })
    assert signup.status_code == 201

    login = await client.post("/api/auth/login", json={
        "email": "unverified@example.com",
        "password": "securepass123",
    })
    assert login.status_code == 403

    token = parse_qs(urlparse(signup.json()["debug_action_url"]).query)["token"][0]
    verified = await client.post("/api/auth/verify-email", json={"token": token})
    assert verified.status_code == 200
    assert (await client.post("/api/auth/login", json={
        "email": "unverified@example.com",
        "password": "securepass123",
    })).status_code == 200


@pytest.mark.asyncio
async def test_account_export_includes_profile_without_credentials(auth_client):
    response = await auth_client.get("/api/auth/me/export")

    assert response.status_code == 200
    assert "attachment; filename=\"travelmind-data-export.json\"" in response.headers["content-disposition"]
    data = response.json()
    assert data["account"]["email"] == "test@example.com"
    assert "preferences" in data
    assert data["trips"] == []
    assert "hashed_password" not in response.text
    assert "auth_action_tokens" not in response.text


@pytest.mark.asyncio
async def test_account_deletion_can_be_restored_with_email_token(client):
    await signup_verified(client, "restore@example.com", "securepass123")
    deletion = await client.post(
        "/api/auth/login",
        json={"email": "restore@example.com", "password": "securepass123"},
    )
    assert deletion.status_code == 200
    client.headers["Authorization"] = f"Bearer {deletion.json()['access_token']}"

    requested = await client.post("/api/auth/me/delete")
    assert requested.status_code == 200
    restore_token = parse_qs(
        urlparse(requested.json()["debug_action_url"]).query
    )["token"][0]

    blocked_login = await client.post(
        "/api/auth/login",
        json={"email": "restore@example.com", "password": "securepass123"},
    )
    assert blocked_login.status_code == 403

    restored = await client.post(
        "/api/auth/restore-account",
        json={"token": restore_token},
    )
    assert restored.status_code == 200
    assert (await client.post(
        "/api/auth/login",
        json={"email": "restore@example.com", "password": "securepass123"},
    )).status_code == 200


@pytest.mark.asyncio
async def test_expired_account_deletion_removes_owned_trips_and_itineraries(client):
    await signup_verified(client, "expired@example.com", "securepass123")
    async with AsyncSessionLocal() as db:
        user = (await db.execute(
            select(User).where(User.email == "expired@example.com")
        )).scalar_one()
        user.deletion_requested_at = datetime.now(timezone.utc) - timedelta(days=31)
        trip = Trip(
            user_id=user.id,
            destination="Chennai",
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
            budget=10000,
            interests=["Culture"],
            travelers=1,
        )
        db.add(trip)
        await db.flush()
        trip_id = trip.id
        db.add(
            ItineraryDay(
                trip_id=trip.id,
                day_number=1,
                title="Day 1",
                activities=[],
                estimated_cost=0,
                meal_suggestions={},
            )
        )
        await db.commit()

    assert await purge_expired_account_deletions() == 1
    async with AsyncSessionLocal() as db:
        assert (await db.execute(
            select(Trip).where(Trip.id == trip_id)
        )).scalar_one_or_none() is None
        assert (await db.execute(
            select(User).where(User.email == "expired@example.com")
        )).scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_password_reset_changes_password_and_is_one_time(client):
    await signup_verified(client, "reset@example.com", "beforepass123")
    requested = await client.post("/api/auth/password-reset/request", json={
        "email": "reset@example.com",
    })
    token = parse_qs(urlparse(requested.json()["debug_action_url"]).query)["token"][0]

    reset = await client.post("/api/auth/password-reset/confirm", json={
        "token": token,
        "password": "afterpass123",
    })
    assert reset.status_code == 200
    assert (await client.post("/api/auth/password-reset/confirm", json={
        "token": token,
        "password": "afterpass123",
    })).status_code == 400
    assert (await client.post("/api/auth/login", json={
        "email": "reset@example.com",
        "password": "beforepass123",
    })).status_code == 401
    assert (await client.post("/api/auth/login", json={
        "email": "reset@example.com",
        "password": "afterpass123",
    })).status_code == 200


# ── Me ──────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_me_authenticated(auth_client):
    resp = await auth_client.get("/api/auth/me")
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "test@example.com"
    assert "id" in data


@pytest.mark.asyncio
async def test_me_no_token(client):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_invalid_token(client):
    client.headers["Authorization"] = "Bearer invalid-token"
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401
