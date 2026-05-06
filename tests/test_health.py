"""Tests for the /health endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert "environment" in body
    assert "checks" in body


@pytest.mark.asyncio
async def test_health_checks_contains_expected_keys(client: AsyncClient) -> None:
    response = await client.get("/health")
    checks = response.json()["checks"]
    assert "lms_adapter" in checks
    assert "voice_provider" in checks


@pytest.mark.asyncio
async def test_health_lms_mock_flag(client: AsyncClient) -> None:
    """When TAP_LMS_USE_MOCK=true (default), adapter should report 'mock'."""
    response = await client.get("/health")
    assert response.json()["checks"]["lms_adapter"] == "mock"


@pytest.mark.asyncio
async def test_liveness_probe(client: AsyncClient) -> None:
    response = await client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


@pytest.mark.asyncio
async def test_readiness_probe(client: AsyncClient) -> None:
    response = await client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
