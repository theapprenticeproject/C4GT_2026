"""
Frappe / TAP LMS REST adapter skeleton.

Implement this adapter in Part 2 by filling each method.
The interface is identical to MockLMSAdapter; no callers need to change.

Authentication: Frappe uses token-based auth via the Authorization header:
  Authorization: token <api_key>:<api_secret>

Docs: https://frappeframework.com/docs/user/en/api/rest
"""

from __future__ import annotations
from typing import Any

import structlog
from httpx import AsyncClient

from app.adapters.lms.base import BaseLMSAdapter
from app.core.config import settings
from app.models.schemas import LearnerActivity, LearnerProfile

logger = structlog.get_logger(__name__)


class FrappeLMSAdapter(BaseLMSAdapter):
    """
    Real TAP LMS adapter calling the Frappe REST API.

    Usage
    -----
    Set the following environment variables and TAP_LMS_USE_MOCK=false:
        TAP_LMS_BASE_URL=https://lms.theapprenticeproject.org
        TAP_LMS_API_KEY=<your_key>
        TAP_LMS_API_SECRET=<your_secret>
    """

    def __init__(self) -> None:
        self._base_url = str(settings.TAP_LMS_BASE_URL).rstrip("/")
        self._headers = {
            "Authorization": f"token {settings.TAP_LMS_API_KEY}:{settings.TAP_LMS_API_SECRET}",
            "Content-Type": "application/json",
        }

    @property
    def _client(self) -> AsyncClient:
        return AsyncClient(base_url=self._base_url, headers=self._headers, timeout=10.0)

    async def get_learner_profile(self, learner_id: str) -> LearnerProfile:
        """
        GET /api/resource/Learner/<learner_id>

        TODO: implement once real API shape is confirmed.
        """
        raise NotImplementedError(
            "FrappeLMSAdapter.get_learner_profile is not yet implemented. "
            "Set TAP_LMS_USE_MOCK=true to use the mock adapter."
        )

    async def get_learner_activity(self, learner_id: str) -> LearnerActivity:
        """
        GET /api/method/tap_lms.api.get_learner_activity?learner_id=<id>

        TODO: implement once real API shape is confirmed.
        """
        raise NotImplementedError(
            "FrappeLMSAdapter.get_learner_activity is not yet implemented."
        )

    async def update_engagement_log(
        self,
        learner_id: str,
        event_type: str,
        metadata: dict[str, Any],
    ) -> None:
        """
        POST /api/method/tap_lms.api.log_engagement

        TODO: implement once real API shape is confirmed.
        """
        raise NotImplementedError(
            "FrappeLMSAdapter.update_engagement_log is not yet implemented."
        )
