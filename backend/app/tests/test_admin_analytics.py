"""Tests for admin analytics endpoints (Module 4)."""
from __future__ import annotations

import pytest
from datetime import datetime, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import AdminAnalytics, TripUsageMetrics, UserActivity
from app.models.user import User
from app.schemas.admin import AdminAnalyticsIn, AdminAnalyticsDashboardOut


@pytest.mark.asyncio
async def test_log_admin_action_creates_audit_trail(admin_client: AsyncClient) -> None:
    """Test that logging an admin action creates an audit trail entry."""
    payload = {
        "action_type": "view_dashboard",
        "action_description": "Admin viewed analytics dashboard",
        "resource_type": None,
        "resource_id": None,
    }
    response = await admin_client.post("/api/admin/actions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["action_type"] == "view_dashboard"
    assert data["action_description"] == "Admin viewed analytics dashboard"
    assert "timestamp" in data
    assert "admin_id" in data


@pytest.mark.asyncio
async def test_get_admin_actions_lists_audit_trail(admin_client: AsyncClient) -> None:
    """Test retrieving admin action logs."""
    # Create a couple of actions
    for i in range(3):
        payload = {
            "action_type": f"action_{i}",
            "action_description": f"Test action {i}",
        }
        response = await admin_client.post("/api/admin/actions", json=payload)
        assert response.status_code == 201
    
    # List actions
    response = await admin_client.get("/api/admin/actions?limit=10&offset=0")
    assert response.status_code == 200
    actions = response.json()
    assert isinstance(actions, list)
    assert len(actions) >= 3


@pytest.mark.asyncio
async def test_admin_action_requires_admin_role(auth_client: AsyncClient) -> None:
    """Test that logging admin actions requires admin role."""
    payload = {
        "action_type": "unauthorized_action",
        "action_description": "Should fail",
    }
    response = await auth_client.post("/api/admin/actions", json=payload)
    assert response.status_code == 403  # Forbidden, not admin


@pytest.mark.asyncio
async def test_get_trip_metrics_returns_404_for_missing_trip(admin_client: AsyncClient) -> None:
    """Test that getting metrics for non-existent trip returns 404."""
    response = await admin_client.get("/api/admin/trip-metrics/99999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_user_activity_returns_404_for_missing_user(admin_client: AsyncClient) -> None:
    """Test that getting activity for non-existent user returns 404."""
    response = await admin_client.get("/api/admin/user-activity/99999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_analytics_dashboard_returns_aggregated_metrics(admin_client: AsyncClient) -> None:
    """Test that analytics dashboard returns aggregated metrics."""
    response = await admin_client.get("/api/admin/dashboard")
    assert response.status_code == 200
    data = response.json()
    
    # Verify dashboard structure
    assert "total_admin_actions" in data
    assert "recent_admin_actions" in data
    assert "top_engaging_trips" in data
    assert "active_users_metrics" in data
    assert "average_engagement_score" in data
    assert "premium_user_percentage" in data
    
    # Verify types
    assert isinstance(data["total_admin_actions"], int)
    assert isinstance(data["recent_admin_actions"], list)
    assert isinstance(data["top_engaging_trips"], list)
    assert isinstance(data["active_users_metrics"], list)
    assert isinstance(data["average_engagement_score"], (int, float))
    assert isinstance(data["premium_user_percentage"], (int, float))
    
    # Verify percentage is in valid range
    assert 0 <= data["premium_user_percentage"] <= 100


@pytest.mark.asyncio
async def test_list_trip_metrics_with_engagement_filter(admin_client: AsyncClient, db: AsyncSession) -> None:
    """Test listing trip metrics with engagement score filter."""
    # Create test metrics with different engagement scores
    from app.models.trip import Trip
    from datetime import date
    
    # Create a test user and two trips
    user = User(email="test_metrics@example.com", hashed_password="fake")
    db.add(user)
    await db.flush()
    
    trip1 = Trip(
        user_id=user.id,
        destination="Paris",
        start_date=date(2024, 6, 1),
        end_date=date(2024, 6, 10),
        budget=5000,
        interests=["culture"],
    )
    trip2 = Trip(
        user_id=user.id,
        destination="Rome",
        start_date=date(2024, 7, 1),
        end_date=date(2024, 7, 7),
        budget=3000,
        interests=["history"],
    )
    db.add(trip1)
    db.add(trip2)
    await db.flush()
    
    # Create metrics with varying engagement scores
    metrics1 = TripUsageMetrics(
        trip_id=trip1.id,
        user_id=user.id,
        engagement_score=85.0,
        itinerary_updates=5,
    )
    metrics2 = TripUsageMetrics(
        trip_id=trip2.id,
        user_id=user.id,
        engagement_score=30.0,
        itinerary_updates=1,
    )
    db.add(metrics1)
    db.add(metrics2)
    await db.commit()
    
    # Query without filter
    response = await admin_client.get("/api/admin/trip-metrics?limit=10&offset=0")
    assert response.status_code == 200
    all_metrics = response.json()
    assert len(all_metrics) >= 1
    
    # Query with engagement filter (>= 50)
    response = await admin_client.get("/api/admin/trip-metrics?limit=10&offset=0&min_engagement=50")
    assert response.status_code == 200
    filtered_metrics = response.json()
    for metric in filtered_metrics:
        assert metric["engagement_score"] >= 50


@pytest.mark.asyncio
async def test_list_user_activity_with_filters(admin_client: AsyncClient, db: AsyncSession) -> None:
    """Test listing user activity with active/premium filters."""
    # Create test users
    user1 = User(email="active_premium@example.com", hashed_password="fake", role="user")
    user2 = User(email="inactive_user@example.com", hashed_password="fake", role="user")
    db.add(user1)
    db.add(user2)
    await db.flush()
    
    # Create activity records
    activity1 = UserActivity(
        user_id=user1.id,
        is_active=True,
        is_premium=True,
        total_trips_created=5,
        user_quality_score=85.0,
    )
    activity2 = UserActivity(
        user_id=user2.id,
        is_active=False,
        is_premium=False,
        total_trips_created=1,
        user_quality_score=30.0,
    )
    db.add(activity1)
    db.add(activity2)
    await db.commit()
    
    # Query active users
    response = await admin_client.get("/api/admin/user-activity?limit=10&offset=0&is_active=true")
    assert response.status_code == 200
    active_users = response.json()
    for user in active_users:
        assert user["is_active"] == True
    
    # Query premium users
    response = await admin_client.get("/api/admin/user-activity?limit=10&offset=0&is_premium=true")
    assert response.status_code == 200
    premium_users = response.json()
    for user in premium_users:
        assert user["is_premium"] == True


@pytest.mark.asyncio
async def test_admin_action_validation_rejects_invalid_data(admin_client: AsyncClient) -> None:
    """Test that admin action validation rejects invalid input."""
    # Missing required field
    payload = {
        "action_description": "Missing action_type",
    }
    response = await admin_client.post("/api/admin/actions", json=payload)
    assert response.status_code == 422  # Validation error
    
    # Invalid action_type (too long)
    payload = {
        "action_type": "x" * 100,  # > 50 chars
        "action_description": "Too long action type",
    }
    response = await admin_client.post("/api/admin/actions", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_admin_analytics_endpoints_require_admin_role(auth_client: AsyncClient) -> None:
    """Test that all admin analytics endpoints require admin role."""
    # Non-admin user should get 403 on protected endpoints
    response = await auth_client.get("/api/admin/actions")
    assert response.status_code == 403
    
    response = await auth_client.get("/api/admin/trip-metrics")
    assert response.status_code == 403
    
    response = await auth_client.get("/api/admin/user-activity")
    assert response.status_code == 403
    
    response = await auth_client.get("/api/admin/dashboard")
    assert response.status_code == 403
