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

import httpx
import structlog
from httpx import AsyncClient

from app.adapters.lms.base import BaseLMSAdapter, LearnerNotFoundError
from app.core.config import settings
from app.core.memoize import memoize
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

    @memoize(ttl=settings.CACHE_TTL, maxsize=settings.CACHE_MAX_SIZE)
    async def get_learner_profile(self, learner_id: str) -> LearnerProfile:
        """
        GET /api/resource/Learner/<learner_id>
        """
        try:
            response = await self._client.get(f"/api/resource/Learner/{learner_id}")
            response.raise_for_status()
            data = response.json().get("data", {})
            if not data:
                raise LearnerNotFoundError(learner_id)

            return LearnerProfile(
                learner_id=learner_id,
                name=data.get("name", "Unknown Learner"),
                phone_number=data.get("phone_number", ""),
                preferred_language=data.get("preferred_language", "en"),
                enrolled_courses=data.get("enrolled_courses", []),
                last_active_at=data.get("last_active_at"),
                completion_percentage=data.get("completion_percentage", 0.0),
                days_inactive=data.get("days_inactive", 0),
            )
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise LearnerNotFoundError(learner_id) from e
            logger.error("frappe_lms.profile.error", error=str(e))
            raise e

    @memoize(ttl=settings.CACHE_TTL, maxsize=settings.CACHE_MAX_SIZE)
    async def get_learner_activity(self, learner_id: str) -> LearnerActivity:
        """
        GET /api/method/tap_lms.api.get_learner_activity?learner_id=<id>
        """
        try:
            response = await self._client.get(
                "/api/method/tap_lms.api.get_learner_activity", params={"learner_id": learner_id}
            )
            response.raise_for_status()
            data = response.json().get("message", {})
            if not data:
                raise LearnerNotFoundError(learner_id)

            return LearnerActivity(
                learner_id=learner_id,
                courses=data.get("courses", []),
                total_completion_percentage=data.get("total_completion_percentage", 0.0),
                days_since_last_login=data.get("days_since_last_login", 0),
            )
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise LearnerNotFoundError(learner_id) from e
            logger.error("frappe_lms.activity.error", error=str(e))
            raise e

    async def update_engagement_log(
        self,
        learner_id: str,
        event_type: str,
        metadata: dict[str, Any],
    ) -> None:
        """
        POST /api/method/tap_lms.api.log_engagement
        """
        payload = {"learner_id": learner_id, "event_type": event_type, "metadata": metadata}
        try:
            response = await self._client.post(
                "/api/method/tap_lms.api.log_engagement", json=payload
            )
            response.raise_for_status()
            logger.info(
                "frappe_lms.engagement_logged", learner_id=learner_id, event_type=event_type
            )
        except httpx.HTTPStatusError as e:
            logger.error("frappe_lms.engagement.error", error=str(e))
            # Fire and forget operation, we don't necessarily raise here unless configured otherwise.
