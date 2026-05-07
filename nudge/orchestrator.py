# nudge/orchestrator.py — Master nudge orchestration engine
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
#
# This is the brain. Given a student, it decides:
#   - Should we nudge? (risk score)
#   - How? (channel selection)
#   - Who? (student vs parent)
#   - What do we say? (conversation context)
#   - What happened? (outcome logging)

import asyncio
import json
import logging
import redis.asyncio as aioredis
from datetime import datetime, timezone
from typing import Optional

from config import get_config
from agent.language_detector import Language, detector
from agent.conversation_flow import (
    ConversationContext, NudgeType, flow_engine
)
from lms.frappe_client import FrappeClient, NudgeRecord
from nudge.dropout_risk import risk_model, RiskScore
from telephony.vapi_client import VAPIClient, CallResult
from telephony.whatsapp_client import WhatsAppClient

logger = logging.getLogger("tap.orchestrator")


class NudgeOrchestrator:
    """End-to-end nudge pipeline for a single student.

    Flow:
      1. Fetch student profile + learning progress from Frappe
      2. Score dropout risk
      3. Skip if risk < threshold or max calls exceeded this week
      4. Determine contact (student vs parent), channel, language
      5. Build conversation context
      6. Fire call via VAPI
      7. If no answer → WhatsApp voice note → WhatsApp text
      8. Log outcome to Frappe + Redis
      9. Online model update when return-to-platform signal arrives
    """

    def __init__(self):
        self._cfg = get_config()
        self._lms = FrappeClient()
        self._vapi = VAPIClient()
        self._wa = WhatsAppClient()
        self._redis: Optional[aioredis.Redis] = None

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            rc = self._cfg.redis
            self._redis = await aioredis.from_url(
                f"redis://{rc.host}:{rc.port}/{rc.db}",
                decode_responses=True,
            )
        return self._redis

    # ── Rate limiting ──────────────────────────────────────────────────

    async def _calls_this_week(self, student_id: str) -> int:
        r = await self._get_redis()
        key = f"calls_week:{student_id}"
        val = await r.get(key)
        return int(val) if val else 0

    async def _increment_call_count(self, student_id: str):
        r = await self._get_redis()
        key = f"calls_week:{student_id}"
        await r.incr(key)
        await r.expire(key, 7 * 86400)   # reset weekly

    # ── Conversation history (memory across calls) ─────────────────────

    async def _get_call_history(self, student_id: str) -> list[dict]:
        r = await self._get_redis()
        key = f"call_history:{student_id}"
        raw = await r.get(key)
        return json.loads(raw) if raw else []

    async def _save_call_outcome(self, student_id: str, outcome: dict):
        r = await self._get_redis()
        key = f"call_history:{student_id}"
        history = await self._get_call_history(student_id)
        history.append(outcome)
        history = history[-10:]  # keep last 10 calls only
        await r.set(key, json.dumps(history), ex=self._cfg.redis.conversation_ttl)

    # ── Main nudge pipeline ────────────────────────────────────────────

    async def nudge_student(self, student_id: str) -> dict:
        """Full nudge pipeline for one student. Returns outcome dict."""
        logger.info("Starting nudge pipeline for student: %s", student_id)

        # ── 1. Fetch from LMS ─────────────────────────────────────────
        profile, progress = await asyncio.gather(
            self._lms.get_student_profile(student_id),
            self._lms.get_learning_progress(student_id),
        )

        if not profile or not progress:
            return {"student_id": student_id, "status": "skipped", "reason": "lms_fetch_failed"}

        # ── 2. Risk scoring ───────────────────────────────────────────
        risk: RiskScore = risk_model.score(student_id, progress, profile)
        logger.info(
            "Risk score for %s: %.3f (%s) — %s",
            student_id, risk.score, risk.risk_level, risk.primary_signal
        )

        if risk.score < self._cfg.nudge.dropout_risk_score_threshold and progress.days_inactive < self._cfg.nudge.inactivity_days_threshold:
            return {
                "student_id": student_id,
                "status": "skipped",
                "reason": "below_threshold",
                "risk_score": risk.score,
            }

        # ── 3. Rate limiting ──────────────────────────────────────────
        calls_this_week = await self._calls_this_week(student_id)
        if calls_this_week >= self._cfg.nudge.max_calls_per_student_per_week:
            return {
                "student_id": student_id,
                "status": "skipped",
                "reason": "max_calls_reached",
                "calls_this_week": calls_this_week,
            }

        # ── 4. Determine language ─────────────────────────────────────
        lang_map = {"hi": Language.HINDI, "mr": Language.MARATHI, "pa": Language.PUNJABI}
        language = lang_map.get(profile.language_preference, Language.HINDI)

        # ── 5. Determine nudge type ───────────────────────────────────
        call_history = await self._get_call_history(student_id)
        last_topics = [h.get("topic") for h in call_history[-3:]]

        if risk.recommended_contact == "parent":
            nudge_type = NudgeType.PARENT_AWARENESS
        elif progress.days_inactive >= 7:
            nudge_type = NudgeType.RETURN_TO_LEARNING
        elif "return" in last_topics and progress.completion_pct < 30:
            nudge_type = NudgeType.LESSON_COMPLETION
        elif progress.streak_days == 0 and progress.total_sessions > 5:
            nudge_type = NudgeType.STREAK_RECOVERY
        else:
            nudge_type = NudgeType.RETURN_TO_LEARNING

        # ── 6. Build conversation context ─────────────────────────────
        is_parent_call = risk.recommended_contact == "parent"
        phone = profile.parent_phone if is_parent_call and profile.parent_phone else profile.phone

        ctx = ConversationContext(
            student_id=student_id,
            student_name=profile.name,
            language=language,
            nudge_type=nudge_type,
            current_lesson=progress.current_lesson,
            completion_pct=progress.completion_pct,
            days_inactive=progress.days_inactive,
            streak_days=progress.streak_days,
            is_parent_call=is_parent_call,
            call_attempt_number=calls_this_week + 1,
        )

        # ── 7. Execute call with channel fallback ─────────────────────
        channel_used = None
        call_result = None

        if risk.recommended_channel == "voice_call":
            call_result = await self._vapi.initiate_call(phone, ctx)
            channel_used = "voice_call"

            if call_result.status in ("no-answer", "failed"):
                logger.info("Call not answered for %s — trying WhatsApp voice note", student_id)
                message = self._get_voice_note_message(ctx)
                success = await self._wa.send_voice_note(phone, message, language, profile.name)
                channel_used = "whatsapp_voice" if success else "whatsapp_text"
                if not success:
                    text_msg = self._wa.get_missed_call_message(profile.name, language)
                    await self._wa.send_text_message(phone, text_msg, language)

        elif risk.recommended_channel == "whatsapp_voice":
            message = self._get_voice_note_message(ctx)
            success = await self._wa.send_voice_note(phone, message, language, profile.name)
            channel_used = "whatsapp_voice" if success else "whatsapp_text"

        else:
            text_msg = self._wa.get_missed_call_message(profile.name, language)
            await self._wa.send_text_message(phone, text_msg, language)
            channel_used = "whatsapp_text"

        # ── 8. Increment call counter ─────────────────────────────────
        await self._increment_call_count(student_id)

        # ── 9. Log outcome ─────────────────────────────────────────────
        outcome = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "channel": channel_used,
            "language": language,
            "topic": nudge_type,
            "call_status": call_result.status if call_result else "not_called",
            "risk_score": risk.score,
        }
        await self._save_call_outcome(student_id, outcome)

        record = NudgeRecord(
            student_id=student_id,
            call_timestamp=outcome["timestamp"],
            language_used=language,
            channel=channel_used,
            call_duration_seconds=call_result.duration_seconds if call_result else 0,
            student_responded=call_result.status == "answered" if call_result else False,
            returned_to_platform=False,    # updated by webhook when student logs in
            nudge_topic=nudge_type,
            escalated_to_human=False,
        )
        await self._lms.write_nudge_record(record)

        return {
            "student_id": student_id,
            "status": "nudged",
            "channel": channel_used,
            "language": language,
            "nudge_type": nudge_type,
            "risk_score": risk.score,
            "call_id": call_result.call_id if call_result else None,
        }

    def _get_voice_note_message(self, ctx: ConversationContext) -> str:
        return flow_engine.get_opening(ctx) + " " + flow_engine.get_closing(ctx)

    # ── Batch nudge (called by scheduler) ────────────────────────────

    async def run_batch(self, max_concurrent: int = 5) -> dict:
        """Fetch all at-risk students and nudge them concurrently."""
        at_risk = await self._lms.get_at_risk_students(
            inactivity_days=self._cfg.nudge.inactivity_days_threshold
        )
        logger.info("Batch nudge: %d at-risk students", len(at_risk))

        semaphore = asyncio.Semaphore(max_concurrent)

        async def bounded_nudge(student_id: str):
            async with semaphore:
                return await self.nudge_student(student_id)

        tasks = [bounded_nudge(s["student_id"]) for s in at_risk]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        summary = {"total": len(at_risk), "nudged": 0, "skipped": 0, "errors": 0}
        for r in results:
            if isinstance(r, Exception):
                summary["errors"] += 1
            elif r.get("status") == "nudged":
                summary["nudged"] += 1
            else:
                summary["skipped"] += 1

        logger.info("Batch complete: %s", summary)
        return summary
