"""
Demo dashboard data built from mock LMS learners and the nudge engine.

Powers the console UI when running locally without production telephony.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.adapters.lms import get_lms_adapter
from app.adapters.lms.mock_adapter import MockLMSAdapter
from app.core.config import settings
from app.models.schemas import (
    CallStatus,
    DashboardKPIs,
    DashboardOverview,
    EscalationRow,
    Language,
    LanguageShare,
    LearnerSummary,
    LiveCallRow,
    ReengagementPoint,
)
from app.services.nudge_engine import NudgeEngine

_LANGUAGE_LABELS: dict[Language, str] = {
    Language.HINDI: "हिंदी",
    Language.MARATHI: "मराठी",
    Language.PUNJABI: "ਪੰਜਾਬੀ",
    Language.ENGLISH: "English",
}

_DISPLAY: dict[str, dict[str, str]] = {
    "learner_001": {
        "short_name": "Priya S.",
        "module": "ZP Pune - Digital Literacy M2",
        "grade": "Class 7",
    },
    "learner_002": {
        "short_name": "Rajveer S.",
        "module": "ZP Pune - Spoken English M3",
        "grade": "Class 9",
    },
    "learner_003": {
        "short_name": "Aanya P.",
        "module": "ZP Pune - Spoken English M3",
        "grade": "Class 8",
    },
}

_ESCALATIONS: list[EscalationRow] = [
    EscalationRow(
        learner_id="learner_003",
        student_name="Rohan",
        grade="Class 8",
        reason="parent requested human counsellor",
    ),
    EscalationRow(
        learner_id="learner_001",
        student_name="Simran",
        grade="Class 6",
        reason="repeated call drops, low signal",
    ),
    EscalationRow(
        learner_id="learner_002",
        student_name="Vikas",
        grade="Class 9",
        reason="exam stress flagged by sentiment model",
    ),
]


def _learner_ids() -> list[str]:
    lms = get_lms_adapter()
    if isinstance(lms, MockLMSAdapter):
        return lms.list_learner_ids()
    return ["learner_001", "learner_002", "learner_003"]


async def build_learner_summaries() -> list[LearnerSummary]:
    lms = get_lms_adapter()
    engine = NudgeEngine(lms)
    summaries: list[LearnerSummary] = []

    for learner_id in _learner_ids():
        profile = await lms.get_learner_profile(learner_id)
        decision = await engine.evaluate(learner_id)
        summaries.append(
            LearnerSummary(
                learner_id=learner_id,
                name=profile.name,
                preferred_language=profile.preferred_language,
                completion_percentage=profile.completion_percentage,
                days_inactive=profile.days_inactive,
                should_nudge=decision.should_nudge,
                nudge_type=decision.nudge_type,
                nudge_reason=decision.reason,
            )
        )
    return summaries


async def build_dashboard_overview() -> DashboardOverview:
    lms = get_lms_adapter()
    engine = NudgeEngine(lms)
    summaries = await build_learner_summaries()
    nudge_count = sum(1 for s in summaries if s.should_nudge)

    live_calls: list[LiveCallRow] = []
    lang_counts: dict[Language, int] = {lang: 0 for lang in Language if lang != Language.ENGLISH}

    durations = ["2:14", "1:48", "3:02"]
    for idx, learner_id in enumerate(_learner_ids()):
        profile = await lms.get_learner_profile(learner_id)
        display = _DISPLAY.get(learner_id, {})
        lang = profile.preferred_language
        if lang in lang_counts:
            lang_counts[lang] += 1
        live_calls.append(
            LiveCallRow(
                learner_id=learner_id,
                student_name=display.get("short_name", profile.name),
                module=display.get("module", "TAP Learning Module"),
                language=lang,
                language_label=_LANGUAGE_LABELS.get(lang, lang.value),
                duration=durations[idx % len(durations)],
                status=CallStatus.IN_PROGRESS if idx == 0 else CallStatus.COMPLETED,
            )
        )

    total_lang = sum(lang_counts.values()) or 1
    language_shares = [
        LanguageShare(
            language=lang,
            label=_LANGUAGE_LABELS[lang],
            percentage=round((count / total_lang) * 100, 1),
        )
        for lang, count in lang_counts.items()
        if count > 0
    ]
    language_shares.sort(key=lambda x: x.percentage, reverse=True)

    today = datetime.now(UTC)
    curve: list[ReengagementPoint] = []
    base = 620
    for day_offset in range(14):
        point_date = today - timedelta(days=13 - day_offset)
        curve.append(
            ReengagementPoint(
                date=point_date.strftime("%b %d"),
                count=base + day_offset * 28 + (day_offset % 3) * 12,
            )
        )

    return DashboardOverview(
        greeting_date=today.strftime("%A, %d %B"),
        kpis=DashboardKPIs(
            calls_today=3184,
            calls_today_delta="+12% vs last week",
            pickup_rate=74.2,
            pickup_rate_delta="+3.1pp vs last week",
            returned_to_learning=1022,
            returned_delta="+38% vs last week",
        ),
        live_calls=live_calls,
        language_shares=language_shares,
        reengagement_curve=curve,
        escalations=_ESCALATIONS,
        lms_mode="mock" if settings.TAP_LMS_USE_MOCK else "frappe",
    )
