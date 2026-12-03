"""Tests for admin authorization and dashboard endpoints."""

import pytest
from sqlalchemy import select

from app.models.user import User
from app.tests.conftest import AsyncClient
from app.tests.conftest import signup_verified


@pytest.mark.asyncio
async def test_admin_cost_dashboard_requires_admin(client: AsyncClient):
    """Non-admin users should receive a 403 on admin routes."""
    # Sign up as normal user
    token = await signup_verified(client, "admin-protect@example.com", "testpass123")

    resp = await client.get("/api/admin/cost-dashboard", headers={
        "Authorization": f"Bearer {token}",
    })
    assert resp.status_code == 403
    assert resp.json()["detail"] == "Admin privileges required"


@pytest.mark.asyncio
async def test_admin_cost_dashboard_returns_data_for_admin(client: AsyncClient):
    """Admin users should be able to fetch the cost dashboard."""
    # Create a user and promote to admin directly in the test DB
    token = await signup_verified(client, "admin-success@example.com", "testpass123")

    # Promote the user by updating the DB through a direct engine session
    from app.db.base import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.email == "admin-success@example.com")
        )
        db_user = result.scalar_one()
        db_user.role = User.Role.admin
        session.add(db_user)
        await session.commit()

    resp = await client.get("/api/admin/cost-dashboard", headers={
        "Authorization": f"Bearer {token}",
    })
    assert resp.status_code == 200
    assert resp.json()["items"] == []
