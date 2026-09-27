"""Tests for authentication endpoints."""
from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app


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
    resp = await client.post("/api/auth/signup", json={
        "email": "test@example.com",
        "password": "testpass123",
    })
    assert resp.status_code == 201
    token = resp.json()["access_token"]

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
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_signup_duplicate_email(client):
    # First signup
    resp = await client.post("/api/auth/signup", json={
        "email": "dup@example.com",
        "password": "pass123",
    })
    assert resp.status_code == 201

    # Duplicate
    resp = await client.post("/api/auth/signup", json={
        "email": "dup@example.com",
        "password": "pass123",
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
    await client.post("/api/auth/signup", json={
        "email": "login@example.com",
        "password": "mypassword",
    })

    resp = await client.post("/api/auth/login", json={
        "email": "login@example.com",
        "password": "mypassword",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await client.post("/api/auth/signup", json={
        "email": "wrong@example.com",
        "password": "correct",
    })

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
