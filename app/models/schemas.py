"""
Domain schemas (Pydantic v2).

These are the canonical data shapes shared across the application.
Each schema owns its own validation rules; adapters translate
between external API shapes and these internal schemas.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

# ── Enumerations ───────────────────────────────────────────────────────────────


class Language(str, Enum):
    """Supported conversation languages."""

    HINDI = "hi"
    MARATHI = "mr"
    PUNJABI = "pa"
    ENGLISH = "en"


class CallStatus(str, Enum):
    """Lifecycle states of a voice call."""

    PENDING = "pending"
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    NO_ANSWER = "no_answer"
    BUSY = "busy"


class NudgeType(str, Enum):
    """Classification of outbound engagement nudges."""

    INACTIVITY_REMINDER = "inactivity_reminder"
    PROGRESS_UPDATE = "progress_update"
    COURSE_RECOMMENDATION = "course_recommendation"
    ASSIGNMENT_DUE = "assignment_due"
    MILESTONE_CELEBRATION = "milestone_celebration"


class ConversationTurn(str, Enum):
    """Speaker role within a conversation turn."""

    AGENT = "agent"
    LEARNER = "learner"
    SYSTEM = "system"


class UrgencyLevel(str, Enum):
    """Urgency level of a nudge."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ── Learner ────────────────────────────────────────────────────────────────────


class LearnerProfile(BaseModel):
    """Snapshot of a TAP LMS learner used for nudge personalisation."""

    model_config = ConfigDict(from_attributes=True)

    learner_id: str = Field(..., description="Unique TAP LMS learner identifier")
    name: str
    phone_number: str = Field(..., pattern=r"^\+?[1-9]\d{7,14}$")
    preferred_language: Language = Language.ENGLISH
    enrolled_courses: list[str] = Field(default_factory=list)
    last_active_at: datetime | None = None
    completion_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    days_inactive: int = Field(default=0, ge=0)


# ── LMS Activity ───────────────────────────────────────────────────────────────


class CourseProgress(BaseModel):
    """Progress snapshot for a single enrolled course."""

    course_id: str
    course_name: str
    completion_percentage: float = Field(ge=0.0, le=100.0)
    last_accessed_at: datetime | None = None
    pending_assignments: int = Field(default=0, ge=0)


class LearnerActivity(BaseModel):
    """Aggregated LMS activity for a learner, used by the nudge engine."""

    learner_id: str
    courses: list[CourseProgress] = Field(default_factory=list)
    total_completion_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    days_since_last_login: int = Field(default=0, ge=0)
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


# ── Calls ──────────────────────────────────────────────────────────────────────


class OutboundCallRequest(BaseModel):
    """Payload to schedule an outbound voice call."""

    learner_id: str
    nudge_type: NudgeType
    preferred_language: Language = Language.ENGLISH
    scheduled_at: datetime | None = None  # None = immediate
    metadata: dict[str, Any] = Field(default_factory=dict)


class CallRecord(BaseModel):
    """Persistent record of a voice call attempt."""

    call_id: UUID = Field(default_factory=uuid4)
    learner_id: str
    nudge_type: NudgeType
    language: Language
    status: CallStatus = CallStatus.PENDING
    provider: str = "mock"  # vapi | twilio | mock
    provider_call_id: str | None = None
    duration_seconds: int | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    error_message: str | None = None


# ── Conversation ───────────────────────────────────────────────────────────────


class ConversationMessage(BaseModel):
    """A single turn in a voice conversation."""

    message_id: UUID = Field(default_factory=uuid4)
    call_id: UUID
    turn: ConversationTurn
    text: str
    language: Language
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class WebhookPayload(BaseModel):
    """
    Normalised inbound webhook payload from any voice provider.

    Adapters (VAPI, Twilio) must translate their native payloads
    into this shape before handing off to the conversation service.
    """

    provider: str
    event_type: str  # call.started | call.ended | transcript | dtmf | etc.
    call_id: str
    learner_id: str | None = None
    transcript: str | None = None
    language_hint: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    received_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


# ── Nudge ──────────────────────────────────────────────────────────────────────


class NudgeDecision(BaseModel):
    """Result of the nudge engine evaluation for a single learner."""

    learner_id: str
    should_nudge: bool
    nudge_type: NudgeType | None = None
    reason: str = ""
    priority: int = Field(default=0, ge=0, le=10)  # higher = more urgent
    next_task: str | None = None
    urgency: UrgencyLevel | None = None
    student_message: str | None = None
    parent_message: str | None = None


# ── API responses ──────────────────────────────────────────────────────────────


class HealthResponse(BaseModel):
    """Response shape for the /health endpoint."""

    status: str
    version: str
    environment: str
    checks: dict[str, str] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """Standard error envelope."""

    error: str
    detail: str | None = None
    request_id: str | None = None


# ── Multilingual voice scripts ─────────────────────────────────────────────────


class MultilingualScript(BaseModel):
    """Voice call script in each supported language."""

    hi: str
    mr: str
    pa: str
    en: str = ""


class VoiceNudgePlan(BaseModel):
    """Nudge decision enriched with LMS context and multilingual voice script."""

    decision: NudgeDecision
    activity: LearnerActivity
    profile_name: str
    preferred_language: Language
    voice_script: MultilingualScript


class LanguageDetectRequest(BaseModel):
    """Request body for language detection."""

    text: str
    fallback: Language = Language.ENGLISH


class LanguageDetectResponse(BaseModel):
    """Language detection result."""

    language: Language
    language_label: str
    confidence: float = Field(ge=0.0, le=1.0)


# ── Dashboard ──────────────────────────────────────────────────────────────────


class DashboardKPIs(BaseModel):
    """Top-level dashboard metrics."""

    calls_today: int
    calls_today_delta: str
    pickup_rate: float
    pickup_rate_delta: str
    returned_to_learning: int
    returned_delta: str


class LiveCallRow(BaseModel):
    """A row in the live-calls table."""

    learner_id: str
    student_name: str
    module: str
    language: Language
    language_label: str
    duration: str
    status: CallStatus


class LanguageShare(BaseModel):
    """Language distribution for today's calls."""

    language: Language
    label: str
    percentage: float


class ReengagementPoint(BaseModel):
    """Single point on the re-engagement curve."""

    date: str
    count: int


class EscalationRow(BaseModel):
    """Pending escalation requiring human follow-up."""

    learner_id: str
    student_name: str
    grade: str
    reason: str


class DashboardOverview(BaseModel):
    """Aggregated dashboard payload for the console UI."""

    greeting_date: str
    kpis: DashboardKPIs
    live_calls: list[LiveCallRow]
    language_shares: list[LanguageShare]
    reengagement_curve: list[ReengagementPoint]
    escalations: list[EscalationRow]
    lms_mode: str


class LearnerSummary(BaseModel):
    """Learner row for students list and campaign views."""

    learner_id: str
    name: str
    preferred_language: Language
    completion_percentage: float
    days_inactive: int
    should_nudge: bool
    nudge_type: NudgeType | None = None
    nudge_reason: str = ""
