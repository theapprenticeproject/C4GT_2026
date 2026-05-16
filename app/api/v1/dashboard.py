"""Dashboard API — aggregates LMS + nudge data for the console UI."""

from __future__ import annotations

from fastapi import APIRouter

from app.models.schemas import DashboardOverview, LearnerSummary
from app.services.demo_data import build_dashboard_overview, build_learner_summaries

router = APIRouter()


@router.get(
    "/overview",
    response_model=DashboardOverview,
    summary="Console dashboard overview",
)
async def dashboard_overview() -> DashboardOverview:
    """KPIs, live calls, language mix, re-engagement curve, and escalations."""
    return await build_dashboard_overview()


@router.get(
    "/learners",
    response_model=list[LearnerSummary],
    summary="All learners with nudge eligibility",
)
async def list_learners() -> list[LearnerSummary]:
    """List learners from LMS with nudge engine evaluation (Module 2)."""
    return await build_learner_summaries()
