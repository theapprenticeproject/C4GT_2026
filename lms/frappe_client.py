# lms/frappe_client.py — TAP LMS (Frappe) REST API client
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>

import httpx
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from config import get_config

logger = logging.getLogger("tap.lms")


@dataclass
class StudentProfile:
    student_id: str
    name: str
    phone: str                          # primary contact (student)
    parent_phone: Optional[str]         # parent/guardian contact
    language_preference: str            # "hi" | "mr" | "pa"
    grade: int
    school_name: str
    gender: str                         # "female" | "male"
    enrolled_courses: list = field(default_factory=list)


@dataclass
class LearningProgress:
    student_id: str
    current_course: str
    current_module: str
    current_lesson: str
    completion_pct: float               # 0.0 – 100.0
    last_active_at: Optional[datetime]
    days_inactive: int
    total_sessions: int
    avg_session_minutes: float
    streak_days: int
    best_performing_subject: str
    struggling_subject: str
    # Raw activity log for dropout risk model
    weekly_session_counts: list = field(default_factory=list)  # last 8 weeks


@dataclass
class NudgeRecord:
    """Written back to Frappe after each call so teachers can see history."""
    student_id: str
    call_timestamp: str
    language_used: str
    channel: str                        # "voice_call" | "whatsapp_voice"
    call_duration_seconds: int
    student_responded: bool
    returned_to_platform: bool
    nudge_topic: str                    # what was discussed
    escalated_to_human: bool


class FrappeClient:
    """Async client for TAP's Frappe LMS REST API.

    Auth: Frappe token-based auth (API Key + API Secret in header).
    All methods return typed dataclasses — no raw dicts leak out.
    """

    def __init__(self):
        cfg = get_config().frappe
        self._base = cfg.base_url.rstrip("/")
        self._headers = {
            "Authorization": f"token {cfg.api_key}:{cfg.api_secret}",
            "Content-Type": "application/json",
        }

    async def get_student_profile(self, student_id: str) -> Optional[StudentProfile]:
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.get(
                    f"{self._base}/api/resource/Student/{student_id}",
                    headers=self._headers,
                )
                r.raise_for_status()
                d = r.json().get("data", {})
                return StudentProfile(
                    student_id=student_id,
                    name=d.get("student_name", ""),
                    phone=d.get("student_mobile_number", ""),
                    parent_phone=d.get("guardian_mobile_number"),
                    language_preference=d.get("preferred_language", "hi"),
                    grade=int(d.get("grade", 0)),
                    school_name=d.get("school", ""),
                    gender=d.get("gender", "female").lower(),
                    enrolled_courses=d.get("enrolled_courses", []),
                )
            except Exception as e:
                logger.error("Failed to fetch student %s: %s", student_id, e)
                return None

    async def get_learning_progress(self, student_id: str) -> Optional[LearningProgress]:
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.get(
                    f"{self._base}/api/method/tap_lms.api.get_student_progress",
                    headers=self._headers,
                    params={"student_id": student_id},
                )
                r.raise_for_status()
                d = r.json().get("message", {})

                last_active_str = d.get("last_active_at")
                last_active = None
                days_inactive = 0
                if last_active_str:
                    last_active = datetime.fromisoformat(last_active_str)
                    days_inactive = (
                        datetime.now(timezone.utc) - last_active.replace(tzinfo=timezone.utc)
                    ).days

                return LearningProgress(
                    student_id=student_id,
                    current_course=d.get("current_course", ""),
                    current_module=d.get("current_module", ""),
                    current_lesson=d.get("current_lesson", ""),
                    completion_pct=float(d.get("completion_pct", 0)),
                    last_active_at=last_active,
                    days_inactive=days_inactive,
                    total_sessions=int(d.get("total_sessions", 0)),
                    avg_session_minutes=float(d.get("avg_session_minutes", 0)),
                    streak_days=int(d.get("streak_days", 0)),
                    best_performing_subject=d.get("best_subject", ""),
                    struggling_subject=d.get("struggling_subject", ""),
                    weekly_session_counts=d.get("weekly_sessions", []),
                )
            except Exception as e:
                logger.error("Failed to fetch progress for %s: %s", student_id, e)
                return None

    async def get_at_risk_students(
        self,
        inactivity_days: int = 3,
        limit: int = 500,
    ) -> list[dict]:
        """Fetch students who haven't logged in for >= inactivity_days."""
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                r = await client.get(
                    f"{self._base}/api/method/tap_lms.api.get_at_risk_students",
                    headers=self._headers,
                    params={"inactivity_days": inactivity_days, "limit": limit},
                )
                r.raise_for_status()
                return r.json().get("message", [])
            except Exception as e:
                logger.error("Failed to fetch at-risk students: %s", e)
                return []

    async def write_nudge_record(self, record: NudgeRecord) -> bool:
        """Write call outcome back to Frappe so teachers can track."""
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.post(
                    f"{self._base}/api/resource/Voice Nudge Log",
                    headers=self._headers,
                    json={
                        "student": record.student_id,
                        "call_timestamp": record.call_timestamp,
                        "language_used": record.language_used,
                        "channel": record.channel,
                        "call_duration_seconds": record.call_duration_seconds,
                        "student_responded": int(record.student_responded),
                        "returned_to_platform": int(record.returned_to_platform),
                        "nudge_topic": record.nudge_topic,
                        "escalated_to_human": int(record.escalated_to_human),
                    },
                )
                r.raise_for_status()
                return True
            except Exception as e:
                logger.error("Failed to write nudge record: %s", e)
                return False

    async def update_student_engagement(
        self, student_id: str, returned: bool
    ) -> bool:
        """Update engagement flag after platform return is detected."""
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.put(
                    f"{self._base}/api/resource/Student/{student_id}",
                    headers=self._headers,
                    json={"last_nudge_returned": returned},
                )
                r.raise_for_status()
                return True
            except Exception as e:
                logger.error("Failed to update engagement for %s: %s", student_id, e)
                return False
