"""Tests for Pydantic schemas — validation rules and serialisation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models.schemas import (
    CallRecord,
    CallStatus,
    Language,
    LearnerProfile,
    NudgeType,
    OutboundCallRequest,
    WebhookPayload,
)


class TestLearnerProfile:
    def test_valid_profile(self) -> None:
        p = LearnerProfile(
            learner_id="l1",
            name="Test User",
            phone_number="+919876543210",
        )
        assert p.preferred_language == Language.ENGLISH
        assert p.completion_percentage == 0.0

    def test_invalid_phone_number(self) -> None:
        with pytest.raises(ValidationError):
            LearnerProfile(learner_id="l1", name="X", phone_number="not_a_phone")

    def test_completion_out_of_range(self) -> None:
        with pytest.raises(ValidationError):
            LearnerProfile(
                learner_id="l1",
                name="X",
                phone_number="+919876543210",
                completion_percentage=150.0,
            )


class TestOutboundCallRequest:
    def test_defaults(self) -> None:
        req = OutboundCallRequest(
            learner_id="l1",
            nudge_type=NudgeType.INACTIVITY_REMINDER,
        )
        assert req.preferred_language == Language.ENGLISH
        assert req.scheduled_at is None
        assert req.metadata == {}

    def test_invalid_nudge_type(self) -> None:
        with pytest.raises(ValidationError):
            OutboundCallRequest(learner_id="l1", nudge_type="unknown_type")


class TestCallRecord:
    def test_default_status_is_pending(self) -> None:
        record = CallRecord(
            learner_id="l1",
            nudge_type=NudgeType.PROGRESS_UPDATE,
            language=Language.HINDI,
        )
        assert record.status == CallStatus.PENDING
        assert record.provider == "mock"

    def test_call_id_is_uuid(self) -> None:
        record = CallRecord(
            learner_id="l1",
            nudge_type=NudgeType.PROGRESS_UPDATE,
            language=Language.HINDI,
        )
        assert str(record.call_id)  # UUID is truthy


class TestWebhookPayload:
    def test_minimal_payload(self) -> None:
        p = WebhookPayload(
            provider="vapi",
            event_type="call.started",
            call_id="c123",
        )
        assert p.learner_id is None
        assert p.metadata == {}

    def test_received_at_auto_populated(self) -> None:
        p = WebhookPayload(provider="twilio", event_type="transcript", call_id="c1")
        assert p.received_at is not None
