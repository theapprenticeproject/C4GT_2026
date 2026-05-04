"""Tests for inbound webhook endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_voice_webhook_accepted(client: AsyncClient) -> None:
    payload = {
        "provider": "mock",
        "event_type": "transcript",
        "call_id": "call_abc123",
        "learner_id": "learner_001",
        "transcript": "नमस्ते, मुझे मदद चाहिए",
        "language_hint": "hi-IN",
        "metadata": {},
    }
    response = await client.post("/api/v1/webhooks/voice", json=payload)
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "accepted"
    assert body["call_id"] == "call_abc123"


@pytest.mark.asyncio
async def test_voice_webhook_missing_required_fields(client: AsyncClient) -> None:
    """Missing event_type / call_id should return 422."""
    response = await client.post("/api/v1/webhooks/voice", json={"provider": "mock"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_whatsapp_webhook_accepted(client: AsyncClient) -> None:
    payload = {"object": "whatsapp_business_account", "entry": []}
    response = await client.post("/api/v1/webhooks/whatsapp", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


@pytest.mark.asyncio
async def test_whatsapp_verify_valid_token(client: AsyncClient) -> None:
    """Meta hub.challenge verification with correct token should echo challenge."""
    params = {
        "hub.mode": "subscribe",
        "hub.verify_token": "tap_verify_token",
        "hub.challenge": "999888",
    }
    response = await client.get("/api/v1/webhooks/whatsapp", params=params)
    assert response.status_code == 200
    assert response.text == "999888"


@pytest.mark.asyncio
async def test_whatsapp_verify_invalid_token(client: AsyncClient) -> None:
    """Wrong verify_token should return 403."""
    params = {
        "hub.mode": "subscribe",
        "hub.verify_token": "wrong_token",
        "hub.challenge": "123",
    }
    response = await client.get("/api/v1/webhooks/whatsapp", params=params)
    assert response.status_code == 403
