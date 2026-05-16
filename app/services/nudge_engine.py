"""
Learning Nudge Engine.

Evaluates whether a learner should receive an outbound engagement call
and decides which nudge type is most appropriate. This is a pure
in-process service; it has no external I/O of its own — the LMS adapter
is injected.
"""

from __future__ import annotations

from collections.abc import Callable

import structlog

from app.adapters.lms import BaseLMSAdapter, LearnerNotFoundError
from app.core.config import settings
from app.core.memoize import memoize
from app.models.schemas import (
    Language,
    LearnerActivity,
    MultilingualScript,
    NudgeDecision,
    NudgeType,
    UrgencyLevel,
    VoiceNudgePlan,
)

logger = structlog.get_logger(__name__)


class NudgeEngine:
    """
    Rule-based nudge decision engine.

    Rules are evaluated in priority order; the first matching rule wins.
    Replace or extend with an ML scoring model in a later iteration.
    """

    def __init__(self, lms_adapter: BaseLMSAdapter) -> None:
        self._lms = lms_adapter

    @memoize(ttl=settings.CACHE_TTL, maxsize=settings.CACHE_MAX_SIZE)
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

    @memoize(ttl=settings.CACHE_TTL, maxsize=settings.CACHE_MAX_SIZE)
    async def build_voice_plan(self, learner_id: str) -> VoiceNudgePlan:
        """Evaluate nudge rules and produce a multilingual voice script."""
        profile = await self._lms.get_learner_profile(learner_id)
        activity = await self._lms.get_learner_activity(learner_id)
        decision = await self.evaluate(learner_id)
        script = self.build_voice_script(activity, decision, profile.preferred_language)
        return VoiceNudgePlan(
            decision=decision,
            activity=activity,
            profile_name=profile.name,
            preferred_language=profile.preferred_language,
            voice_script=script,
        )

    def build_voice_script(
        self,
        activity: LearnerActivity,
        decision: NudgeDecision,
        language: Language,
    ) -> MultilingualScript:
        """Generate personalised call scripts in Hindi, Marathi, and Punjabi."""
        task = decision.next_task or "your pending learning tasks"
        completion = int(activity.total_completion_percentage)
        inactive = activity.days_since_last_login

        hi = (
            f"नमस्ते! मैं Dhwani हूँ, TAP की ओर से। आपने {inactive} दिनों से लॉगिन नहीं किया। "
            f"आपका कोर्स {completion}% पूरा है। कृपया आज {task} पर काम करें।"
        )
        mr = (
            f"नमस्कार! मी Dhwani, TAP कडून बोलतेय. तुम्ही {inactive} दिवसांपासून लॉगिन केलेले नाही. "
            f"तुमचा कोर्स {completion}% पूर्ण आहे. कृपया आज {task} पूर्ण करा."
        )
        pa = (
            f"ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ Dhwani, TAP ਵਲੋਂ ਬੋਲ ਰਹੀ ਹਾਂ। ਤੁਸੀਂ {inactive} ਦਿਨਾਂ ਤੋਂ ਲੌਗਇਨ ਨਹੀਂ ਕੀਤਾ। "
            f"ਤੁਹਾਡਾ ਕੋਰਸ {completion}% ਪੂਰਾ ਹੈ। ਕਿਰਪਾ ਕਰਕੇ ਅੱਜ {task} 'ਤੇ ਕੰਮ ਕਰੋ।"
        )
        en = (
            f"Hello! This is Dhwani from TAP. You have not logged in for {inactive} days. "
            f"Your course is {completion}% complete. Please work on {task} today."
        )

        if decision.nudge_type == NudgeType.MILESTONE_CELEBRATION:
            hi = f"बधाई हो! आपने {completion}% पूरा कर लिया है। बस थोड़ा और — {task}!"
            mr = f"अभिनंदन! तुम्ही {completion}% पूर्ण केले आहे. थोडं अजून — {task}!"
            pa = f"ਵਧਾਈਆਂ! ਤੁਸੀਂ {completion}% ਪੂਰਾ ਕਰ ਲਿਆ ਹੈ। ਹੋਰ ਥੋੜਾ — {task}!"
            en = f"Congratulations! You are at {completion}% completion. Almost there — {task}!"

        _ = language  # reserved for future primary-language emphasis
        return MultilingualScript(hi=hi, mr=mr, pa=pa, en=en)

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

    def _rules(self) -> list[Callable[[LearnerActivity], NudgeDecision]]:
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
                next_task="Login to the learning portal",
                urgency=UrgencyLevel.HIGH,
                student_message="It's been a while since you last studied. Let's get back on track!",
                parent_message="We noticed your child hasn't logged in recently. Please encourage them to continue learning.",
            )
        return NudgeDecision(learner_id=activity.learner_id, should_nudge=False)

    def _rule_pending_assignments(self, activity: LearnerActivity) -> NudgeDecision:
        """Nudge if any course has ≥ 3 pending assignments."""
        overdue_courses = [c for c in activity.courses if c.pending_assignments >= 3]
        if overdue_courses:
            course_names = ", ".join(c.course_name for c in overdue_courses)
            return NudgeDecision(
                learner_id=activity.learner_id,
                should_nudge=True,
                nudge_type=NudgeType.ASSIGNMENT_DUE,
                reason=f"{len(overdue_courses)} course(s) with ≥3 pending assignments",
                priority=8,
                next_task=f"Complete pending assignments for: {course_names}",
                urgency=UrgencyLevel.HIGH,
                student_message="You have some pending assignments waiting for you. Let's finish them up!",
                parent_message="Your child has a few pending assignments. A little reminder from you would help.",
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
                next_task="Finish the remaining lessons to complete your courses",
                urgency=UrgencyLevel.LOW,
                student_message="Great job! You are almost there. Keep up the fantastic work!",
                parent_message="Your child is doing great and is near completing their courses. Celebrate this progress with them!",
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
                next_task="Login and spend 15 minutes learning",
                urgency=UrgencyLevel.MEDIUM,
                student_message="Just a quick reminder to check out your courses today.",
                parent_message="A quick check-in: your child hasn't learned today. A gentle nudge might help.",
            )
        return NudgeDecision(learner_id=activity.learner_id, should_nudge=False)
