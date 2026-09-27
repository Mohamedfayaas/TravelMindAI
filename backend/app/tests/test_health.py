"""Tests for health check endpoint."""
import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    """Health endpoint returns 200 or 503 (degraded without Redis)."""
    resp = await client.get("/api/health")
    assert resp.status_code in (200, 503)
    data = resp.json()
    assert "status" in data
    assert "checks" in data
    assert "database" in data["checks"]


@pytest.mark.asyncio
async def test_health_returns_version(client):
    """Health response includes app version and environment."""
    resp = await client.get("/api/health")
    data = resp.json()
    assert "version" in data
    assert "environment" in data
