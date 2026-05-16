"""Tests for dashboard and language APIs."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_dashboard_overview(client) -> None:
    response = await client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["kpis"]["calls_today"] > 0
    assert len(data["live_calls"]) >= 3
    assert len(data["language_shares"]) >= 1
    assert len(data["reengagement_curve"]) == 14
    assert data["lms_mode"] == "mock"


@pytest.mark.asyncio
async def test_dashboard_learners(client) -> None:
    response = await client.get("/api/v1/dashboard/learners")
    assert response.status_code == 200
    learners = response.json()
    assert len(learners) == 3
    assert any(l["should_nudge"] for l in learners)


@pytest.mark.asyncio
async def test_language_detect_hindi(client) -> None:
    response = await client.post(
        "/api/v1/language/detect",
        json={"text": "नमस्ते, मुझे मदद चाहिए"},
    )
    assert response.status_code == 200
    assert response.json()["language"] == "hi"


@pytest.mark.asyncio
async def test_language_detect_punjabi(client) -> None:
    response = await client.post(
        "/api/v1/language/detect",
        json={"text": "ਮੈਨੂੰ ਸਕੂਲ ਜਾਣਾ ਹੈ"},
    )
    assert response.status_code == 200
    assert response.json()["language"] == "pa"


@pytest.mark.asyncio
async def test_voice_nudge_plan(client) -> None:
    response = await client.get("/api/v1/nudge/learner_003/voice-plan")
    assert response.status_code == 200
    data = response.json()
    assert "voice_script" in data
    assert "नमस्कार" in data["voice_script"]["mr"] or "नमस्ते" in data["voice_script"]["hi"]
