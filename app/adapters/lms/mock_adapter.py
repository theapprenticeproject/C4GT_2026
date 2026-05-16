"""
Mock TAP LMS adapter.

Returns deterministic in-memory data. Used automatically when
TAP_LMS_USE_MOCK=true (the default). Replace with FrappeLMSAdapter
in Part 2 by setting TAP_LMS_USE_MOCK=false and providing credentials.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import structlog

from app.adapters.lms.base import BaseLMSAdapter, LearnerNotFoundError
from app.core.config import settings
from app.core.memoize import memoize
from app.models.schemas import (
    CourseProgress,
    Language,
    LearnerActivity,
    LearnerProfile,
)

logger = structlog.get_logger(__name__)

# ── Seed data ──────────────────────────────────────────────────────────────────

_MOCK_LEARNERS: dict[str, LearnerProfile] = {
    "learner_001": LearnerProfile(
        learner_id="learner_001",
        name="Priya Sharma",
        phone_number="+919876543210",
        preferred_language=Language.HINDI,
        enrolled_courses=["digital_literacy_101", "financial_basics_201"],
        last_active_at=datetime.now(UTC) - timedelta(days=5),
        completion_percentage=42.0,
        days_inactive=5,
    ),
    "learner_002": LearnerProfile(
        learner_id="learner_002",
        name="Rajveer Singh",
        phone_number="+919988776655",
        preferred_language=Language.PUNJABI,
        enrolled_courses=["digital_literacy_101"],
        last_active_at=datetime.now(UTC) - timedelta(days=1),
        completion_percentage=80.0,
        days_inactive=1,
    ),
    "learner_003": LearnerProfile(
        learner_id="learner_003",
        name="Sneha Patil",
        phone_number="+919123456789",
        preferred_language=Language.MARATHI,
        enrolled_courses=["digital_literacy_101", "entrepreneurship_301"],
        last_active_at=datetime.now(UTC) - timedelta(days=10),
        completion_percentage=15.0,
        days_inactive=10,
    ),
}

_MOCK_COURSES: dict[str, list[CourseProgress]] = {
    "learner_001": [
        CourseProgress(
            course_id="digital_literacy_101",
            course_name="Digital Literacy 101",
            completion_percentage=75.0,
            last_accessed_at=datetime.now(UTC) - timedelta(days=5),
            pending_assignments=1,
        ),
        CourseProgress(
            course_id="financial_basics_201",
            course_name="Financial Basics",
            completion_percentage=10.0,
            last_accessed_at=datetime.now(UTC) - timedelta(days=12),
            pending_assignments=3,
        ),
    ],
    "learner_002": [
        CourseProgress(
            course_id="digital_literacy_101",
            course_name="Digital Literacy 101",
            completion_percentage=80.0,
            last_accessed_at=datetime.now(UTC) - timedelta(days=1),
            pending_assignments=0,
        ),
    ],
    "learner_003": [
        CourseProgress(
            course_id="digital_literacy_101",
            course_name="Digital Literacy 101",
            completion_percentage=20.0,
            last_accessed_at=datetime.now(UTC) - timedelta(days=10),
            pending_assignments=4,
        ),
        CourseProgress(
            course_id="entrepreneurship_301",
            course_name="Entrepreneurship Fundamentals",
            completion_percentage=5.0,
            last_accessed_at=datetime.now(UTC) - timedelta(days=10),
            pending_assignments=2,
        ),
    ],
}


class MockLMSAdapter(BaseLMSAdapter):
    """In-memory mock implementation of BaseLMSAdapter."""

    def list_learner_ids(self) -> list[str]:
        """Return all seeded learner IDs (demo / dashboard use)."""
        return list(_MOCK_LEARNERS.keys())

    @memoize(ttl=settings.CACHE_TTL, maxsize=settings.CACHE_MAX_SIZE)
    async def get_learner_profile(self, learner_id: str) -> LearnerProfile:
        profile = _MOCK_LEARNERS.get(learner_id)
        if not profile:
            raise LearnerNotFoundError(learner_id)
        logger.debug("mock_lms.get_learner_profile", learner_id=learner_id)
        return profile

    @memoize(ttl=settings.CACHE_TTL, maxsize=settings.CACHE_MAX_SIZE)
    async def get_learner_activity(self, learner_id: str) -> LearnerActivity:
        if learner_id not in _MOCK_LEARNERS:
            raise LearnerNotFoundError(learner_id)

        courses = _MOCK_COURSES.get(learner_id, [])
        total_pct = sum(c.completion_percentage for c in courses) / len(courses) if courses else 0.0
        profile = _MOCK_LEARNERS[learner_id]
        logger.debug("mock_lms.get_learner_activity", learner_id=learner_id)
        return LearnerActivity(
            learner_id=learner_id,
            courses=courses,
            total_completion_percentage=round(total_pct, 2),
            days_since_last_login=profile.days_inactive,
        )

    async def update_engagement_log(
        self,
        learner_id: str,
        event_type: str,
        metadata: dict[str, Any],
    ) -> None:
        logger.info(
            "mock_lms.engagement_log",
            learner_id=learner_id,
            event_type=event_type,
            metadata=metadata,
        )
        # No-op in mock — real adapter will POST to Frappe REST API
