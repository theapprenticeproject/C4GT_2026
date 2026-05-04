"""Tests for the Mock LMS adapter."""

from __future__ import annotations

import pytest

from app.adapters.lms.base import LearnerNotFoundError
from app.adapters.lms.mock_adapter import MockLMSAdapter
from app.models.schemas import Language


@pytest.fixture
def adapter() -> MockLMSAdapter:
    return MockLMSAdapter()


@pytest.mark.asyncio
async def test_get_known_learner(adapter: MockLMSAdapter) -> None:
    profile = await adapter.get_learner_profile("learner_001")
    assert profile.learner_id == "learner_001"
    assert profile.preferred_language == Language.HINDI


@pytest.mark.asyncio
async def test_get_unknown_learner_raises(adapter: MockLMSAdapter) -> None:
    with pytest.raises(LearnerNotFoundError):
        await adapter.get_learner_profile("nonexistent_xyz")


@pytest.mark.asyncio
async def test_get_learner_activity_returns_courses(adapter: MockLMSAdapter) -> None:
    activity = await adapter.get_learner_activity("learner_001")
    assert activity.learner_id == "learner_001"
    assert len(activity.courses) > 0
    assert 0 <= activity.total_completion_percentage <= 100


@pytest.mark.asyncio
async def test_get_learner_activity_unknown_raises(adapter: MockLMSAdapter) -> None:
    with pytest.raises(LearnerNotFoundError):
        await adapter.get_learner_activity("ghost_learner")


@pytest.mark.asyncio
async def test_update_engagement_log_noop(adapter: MockLMSAdapter) -> None:
    """Should not raise — mock silently logs."""
    await adapter.update_engagement_log(
        learner_id="learner_001",
        event_type="call_attempted",
        metadata={"call_id": "c1"},
    )


@pytest.mark.asyncio
async def test_all_seed_learners_have_activity(adapter: MockLMSAdapter) -> None:
    for lid in ("learner_001", "learner_002", "learner_003"):
        activity = await adapter.get_learner_activity(lid)
        assert activity.learner_id == lid
