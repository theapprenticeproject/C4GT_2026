"""
Learning Nudge Engine.

Evaluates whether a learner should receive an outbound engagement call
and decides which nudge type is most appropriate. This is a pure
in-process service; it has no external I/O of its own — the LMS adapter
is injected.
"""

from __future__ import annotations
from typing import Callable, List

import structlog

from app.adapters.lms import BaseLMSAdapter, LearnerNotFoundError
from app.core.config import settings
from app.models.schemas import LearnerActivity, NudgeDecision, NudgeType

logger = structlog.get_logger(__name__)


class NudgeEngine:
    """
    Rule-based nudge decision engine.

    Rules are evaluated in priority order; the first matching rule wins.
    Replace or extend with an ML scoring model in a later iteration.
    """

    def __init__(self, lms_adapter: BaseLMSAdapter) -> None:
        self._lms = lms_adapter

    async def evaluate(self, learner_id: str) -> NudgeDecision:
        """
        Evaluate nudge eligibility for a single learner.

        Returns a NudgeDecision with should_nudge=True if any rule fires.
        """
        try:
            activity = await self._lms.get_learner_activity(learner_id)
        except LearnerNotFoundError:
            logger.warning("nudge_engine.learner_not_found", learner_id=learner_id)
            return NudgeDecision(
                learner_id=learner_id,
                should_nudge=False,
                reason="Learner not found in LMS",
            )

        decision = self._apply_rules(activity)
        logger.info(
            "nudge_engine.decision",
            learner_id=learner_id,
            should_nudge=decision.should_nudge,
            nudge_type=decision.nudge_type,
            reason=decision.reason,
        )
        return decision

    # ── Rule evaluation ────────────────────────────────────────────────────────

    def _apply_rules(self, activity: LearnerActivity) -> NudgeDecision:
        """Apply rules in descending priority order."""
        for rule in self._rules():
            decision = rule(activity)
            if decision.should_nudge:
                return decision

        return NudgeDecision(
            learner_id=activity.learner_id,
            should_nudge=False,
            reason="No nudge rule matched",
            priority=0,
        )

    def _rules(self) -> List[Callable[[LearnerActivity], NudgeDecision]]:
        """Return ordered list of rule functions."""
        return [
            self._rule_high_inactivity,
            self._rule_pending_assignments,
            self._rule_near_completion,
            self._rule_moderate_inactivity,
        ]

    def _rule_high_inactivity(self, activity: LearnerActivity) -> NudgeDecision:
        """Nudge if inactive for ≥ 2× the configured threshold."""
        threshold = settings.NUDGE_INACTIVITY_DAYS * 2
        if activity.days_since_last_login >= threshold:
            return NudgeDecision(
                learner_id=activity.learner_id,
                should_nudge=True,
                nudge_type=NudgeType.INACTIVITY_REMINDER,
                reason=f"Inactive for {activity.days_since_last_login} days (high-priority threshold: {threshold})",
                priority=9,
            )
        return NudgeDecision(learner_id=activity.learner_id, should_nudge=False)

    def _rule_pending_assignments(self, activity: LearnerActivity) -> NudgeDecision:
        """Nudge if any course has ≥ 3 pending assignments."""
        overdue_courses = [c for c in activity.courses if c.pending_assignments >= 3]
        if overdue_courses:
            return NudgeDecision(
                learner_id=activity.learner_id,
                should_nudge=True,
                nudge_type=NudgeType.ASSIGNMENT_DUE,
                reason=f"{len(overdue_courses)} course(s) with ≥3 pending assignments",
                priority=8,
            )
        return NudgeDecision(learner_id=activity.learner_id, should_nudge=False)

    def _rule_near_completion(self, activity: LearnerActivity) -> NudgeDecision:
        """Celebrate / motivate learner when ≥ 75% overall complete."""
        if activity.total_completion_percentage >= 75.0:
            return NudgeDecision(
                learner_id=activity.learner_id,
                should_nudge=True,
                nudge_type=NudgeType.MILESTONE_CELEBRATION,
                reason=f"Overall completion at {activity.total_completion_percentage:.0f}%",
                priority=6,
            )
        return NudgeDecision(learner_id=activity.learner_id, should_nudge=False)

    def _rule_moderate_inactivity(self, activity: LearnerActivity) -> NudgeDecision:
        """Nudge if inactive for ≥ the configured base threshold."""
        if activity.days_since_last_login >= settings.NUDGE_INACTIVITY_DAYS:
            return NudgeDecision(
                learner_id=activity.learner_id,
                should_nudge=True,
                nudge_type=NudgeType.INACTIVITY_REMINDER,
                reason=f"Inactive for {activity.days_since_last_login} days",
                priority=5,
            )
        return NudgeDecision(learner_id=activity.learner_id, should_nudge=False)
