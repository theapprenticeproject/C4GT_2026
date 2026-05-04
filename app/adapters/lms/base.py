"""
TAP LMS Adapter interface.

Defines the abstract contract that both the mock adapter (used in tests
and local development) and the real Frappe REST adapter (Part 2) must
implement. New adapters only need to sub-class BaseLMSAdapter.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.models.schemas import LearnerActivity, LearnerProfile


class BaseLMSAdapter(ABC):
    """Abstract base class for all TAP LMS adapters."""

    @abstractmethod
    async def get_learner_profile(self, learner_id: str) -> LearnerProfile:
        """
        Fetch a learner's profile by their TAP LMS learner ID.

        Raises:
            LearnerNotFoundError: if the learner does not exist.
            LMSUnavailableError: if the LMS cannot be reached.
        """

    @abstractmethod
    async def get_learner_activity(self, learner_id: str) -> LearnerActivity:
        """
        Return the learner's recent LMS activity (courses, last login, etc.).

        Raises:
            LearnerNotFoundError: if the learner does not exist.
            LMSUnavailableError: if the LMS cannot be reached.
        """

    @abstractmethod
    async def update_engagement_log(
        self,
        learner_id: str,
        event_type: str,
        metadata: dict[str, Any],
    ) -> None:
        """
        Post an engagement event back to the LMS (e.g. call_attempted).

        This is a fire-and-forget operation; callers should not depend
        on a return value.
        """


# ── Domain exceptions ──────────────────────────────────────────────────────────


class LearnerNotFoundError(Exception):
    """Raised when a learner ID cannot be resolved in the LMS."""

    def __init__(self, learner_id: str) -> None:
        super().__init__(f"Learner not found: {learner_id!r}")
        self.learner_id = learner_id


class LMSUnavailableError(Exception):
    """Raised when the LMS API is unreachable or returns a server error."""
