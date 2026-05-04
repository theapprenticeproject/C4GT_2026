"""LMS adapters package — exposes factory function."""

from __future__ import annotations

from app.adapters.lms.base import BaseLMSAdapter, LearnerNotFoundError, LMSUnavailableError
from app.adapters.lms.mock_adapter import MockLMSAdapter


def get_lms_adapter() -> BaseLMSAdapter:
    """
    Return the correct LMS adapter based on configuration.

    When TAP_LMS_USE_MOCK is True (default), the MockLMSAdapter is used.
    Set TAP_LMS_USE_MOCK=false and provide TAP_LMS_API_KEY / TAP_LMS_API_SECRET
    to switch to the real Frappe adapter.
    """
    from app.core.config import settings  # avoid circular imports

    if settings.TAP_LMS_USE_MOCK:
        return MockLMSAdapter()

    from app.adapters.lms.frappe_adapter import FrappeLMSAdapter

    return FrappeLMSAdapter()


__all__ = [
    "BaseLMSAdapter",
    "LearnerNotFoundError",
    "LMSUnavailableError",
    "MockLMSAdapter",
    "get_lms_adapter",
]
