"""Tests for multilingual voice script generation."""

from __future__ import annotations

import pytest
import pytest_asyncio

from app.adapters.lms.mock_adapter import MockLMSAdapter
from app.models.schemas import Language
from app.services.nudge_engine import NudgeEngine


@pytest_asyncio.fixture
async def engine() -> NudgeEngine:
    return NudgeEngine(lms_adapter=MockLMSAdapter())


@pytest.mark.asyncio
async def test_build_voice_plan_has_all_languages(engine: NudgeEngine) -> None:
    plan = await engine.build_voice_plan("learner_001")
    assert plan.voice_script.hi
    assert plan.voice_script.mr
    assert plan.voice_script.pa
    assert plan.decision.learner_id == "learner_001"


@pytest.mark.asyncio
async def test_milestone_script(engine: NudgeEngine) -> None:
    plan = await engine.build_voice_plan("learner_002")
    assert plan.decision.nudge_type == "milestone_celebration"
    assert "बधाई" in plan.voice_script.hi or "Congratulations" in plan.voice_script.en
