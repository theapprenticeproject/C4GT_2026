"""
Nudge API Router.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.adapters.lms.base import BaseLMSAdapter, LearnerNotFoundError
from app.adapters.lms.frappe_adapter import FrappeLMSAdapter
from app.adapters.lms.mock_adapter import MockLMSAdapter
from app.core.config import settings
from app.models.schemas import LearnerActivity, NudgeDecision, VoiceNudgePlan
from app.services.nudge_engine import NudgeEngine

router = APIRouter()


def get_lms_adapter() -> BaseLMSAdapter:
    if settings.TAP_LMS_USE_MOCK:
        return MockLMSAdapter()
    return FrappeLMSAdapter()


def get_nudge_engine(lms_adapter: BaseLMSAdapter = Depends(get_lms_adapter)) -> NudgeEngine:
    return NudgeEngine(lms_adapter)


@router.get(
    "/{learner_id}/context",
    response_model=LearnerActivity,
    summary="Fetch learner activity context",
    description="Fetches the learner's LMS activity context.",
)
async def get_learner_context(
    learner_id: str, lms_adapter: BaseLMSAdapter = Depends(get_lms_adapter)
) -> LearnerActivity:
    try:
        activity = await lms_adapter.get_learner_activity(learner_id)
        return activity
    except LearnerNotFoundError as e:
        raise HTTPException(status_code=404, detail="Learner not found") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get(
    "/{learner_id}/plan",
    response_model=NudgeDecision,
    summary="Generate a nudge plan for a learner",
    description="Fetches the learner's LMS activity context and evaluates the nudge rules to generate a nudge plan including next_task, urgency, and messages.",
)
async def generate_nudge_plan(
    learner_id: str, nudge_engine: NudgeEngine = Depends(get_nudge_engine)
) -> NudgeDecision:
    try:
        # evaluate catches LearnerNotFoundError and returns should_nudge=False
        decision = await nudge_engine.evaluate(learner_id)
        if not decision.should_nudge and "not found" in decision.reason.lower():
            raise HTTPException(status_code=404, detail="Learner not found")
        return decision
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get(
    "/{learner_id}/voice-plan",
    response_model=VoiceNudgePlan,
    summary="LMS context + multilingual voice script",
)
async def get_voice_nudge_plan(
    learner_id: str, nudge_engine: NudgeEngine = Depends(get_nudge_engine)
) -> VoiceNudgePlan:
    try:
        return await nudge_engine.build_voice_plan(learner_id)
    except LearnerNotFoundError as e:
        raise HTTPException(status_code=404, detail="Learner not found") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
