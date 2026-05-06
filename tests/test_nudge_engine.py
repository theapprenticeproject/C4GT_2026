"""Tests for the NudgeEngine service."""

from __future__ import annotations

import pytest
import pytest_asyncio

from app.adapters.lms.mock_adapter import MockLMSAdapter
from app.models.schemas import LearnerActivity, NudgeType, UrgencyLevel
from app.services.nudge_engine import NudgeEngine


@pytest_asyncio.fixture
async def engine() -> NudgeEngine:
    return NudgeEngine(lms_adapter=MockLMSAdapter())


# ── Mock learner scenarios from mock_adapter seed data ─────────────────────────
# learner_001: 5 days inactive, 42% complete, 1 pending assignment
# learner_002: 1 day inactive, 80% complete, 0 pending assignments
# learner_003: 10 days inactive, 15% complete, 6 pending assignments total


@pytest.mark.asyncio
async def test_high_inactivity_triggers_nudge(engine: NudgeEngine) -> None:
    """learner_003 has been inactive 10 days — should fire high-priority nudge."""
    decision = await engine.evaluate("learner_003")
    assert decision.should_nudge is True
    assert decision.nudge_type == NudgeType.INACTIVITY_REMINDER
    assert decision.priority >= 7
    assert decision.next_task is not None
    assert decision.urgency == UrgencyLevel.HIGH
    assert decision.student_message is not None
    assert decision.parent_message is not None


@pytest.mark.asyncio
async def test_pending_assignments_triggers_nudge(engine: NudgeEngine) -> None:
    """learner_003 has 6 total pending assignments — ASSIGNMENT_DUE should fire."""
    decision = await engine.evaluate("learner_003")
    assert decision.should_nudge is True
    # Either INACTIVITY_REMINDER (higher priority) or ASSIGNMENT_DUE is acceptable
    assert decision.nudge_type in {NudgeType.INACTIVITY_REMINDER, NudgeType.ASSIGNMENT_DUE}


@pytest.mark.asyncio
async def test_near_completion_milestone(engine: NudgeEngine) -> None:
    """learner_002 is at 80% completion — should receive MILESTONE_CELEBRATION."""
    decision = await engine.evaluate("learner_002")
    assert decision.should_nudge is True
    assert decision.nudge_type == NudgeType.MILESTONE_CELEBRATION
    assert decision.next_task is not None
    assert decision.urgency == UrgencyLevel.LOW
    assert decision.student_message is not None
    assert decision.parent_message is not None


@pytest.mark.asyncio
async def test_unknown_learner_no_nudge(engine: NudgeEngine) -> None:
    """Non-existent learner should return should_nudge=False without raising."""
    decision = await engine.evaluate("learner_does_not_exist")
    assert decision.should_nudge is False
    assert "not found" in decision.reason.lower()

@pytest.mark.asyncio
async def test_moderate_inactivity_triggers_nudge(engine: NudgeEngine) -> None:
    """Mock an activity with 5 days inactive and no pending assignments."""
    activity = LearnerActivity(
        learner_id="test_learner",
        days_since_last_login=5,
        courses=[],
        total_completion_percentage=0.0,
    )
    decision = engine._rule_moderate_inactivity(activity)
    assert decision.should_nudge is True
    assert decision.nudge_type == NudgeType.INACTIVITY_REMINDER
    assert decision.urgency == UrgencyLevel.MEDIUM


@pytest.mark.asyncio
async def test_decision_has_learner_id(engine: NudgeEngine) -> None:
    decision = await engine.evaluate("learner_001")
    assert decision.learner_id == "learner_001"
