"""Pytest configuration and shared fixtures."""
from __future__ import annotations

import asyncio
import os
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from urllib.parse import parse_qs, urlparse
from sqlalchemy.ext.asyncio import AsyncSession

# Use test database
# Use a temporary file-based SQLite DB for tests to avoid in-memory sharing issues.
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_db.sqlite"
os.environ["JWT_SECRET_KEY"] = "test-secret-key"
os.environ["OPENAI_API_KEY"] = "test-openai-key"
os.environ["REDIS_URL"] = "redis://localhost:6379/9"  # Use DB 9 for tests
os.environ["ENVIRONMENT"] = "testing"

from app.db.base import Base, engine
from app import models  # Ensure ORM models are imported and registered before metadata creation


async def signup_verified(client: AsyncClient, email: str, password: str) -> str:
    """Create and verify a test account, returning its access token."""
    signup = await client.post("/api/auth/signup", json={"email": email, "password": password})
    assert signup.status_code == 201, signup.text
    action_url = signup.json()["debug_action_url"]
    token = parse_qs(urlparse(action_url).query)["token"][0]
    verified = await client.post("/api/auth/verify-email", json={"token": token})
    assert verified.status_code == 200, verified.text
    login = await client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


@pytest.fixture
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an event loop for each test."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    asyncio.set_event_loop(None)
    loop.close()


@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_database() -> AsyncGenerator[None, None]:
    """Create and drop tables for each test."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Create an unauthenticated HTTP test client."""
    from app.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth_client(client: AsyncClient) -> AsyncGenerator[AsyncClient, None]:
    """Create an authenticated HTTP test client."""
    token = await signup_verified(client, "test@example.com", "testpass123")
    client.headers["Authorization"] = f"Bearer {token}"
    yield client


@pytest_asyncio.fixture
async def admin_client(client: AsyncClient) -> AsyncGenerator[AsyncClient, None]:
    """Create an authenticated HTTP test client with admin role."""
    from app.core.security import hash_password
    from app.models.user import User
    from app.db.base import AsyncSessionLocal
    
    # Create admin user directly in database
    async with AsyncSessionLocal() as db:
        admin_user = User(
            email="admin@example.com",
            hashed_password=hash_password("adminpass123"),
            role="admin"
        )
        db.add(admin_user)
        await db.commit()
    
    # Sign in as admin
    resp = await client.post("/api/auth/login", json={
        "email": "admin@example.com",
        "password": "adminpass123",
    })
    assert resp.status_code == 200, f"Admin login failed: {resp.text}"
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    yield client



@pytest_asyncio.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    """Provide database session for tests that need direct DB access."""
    from app.db.base import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        yield session


