# tests/test_suite.py — Comprehensive tests for TAP Voice Agent
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
#
# Run: python -m pytest tests/test_suite.py -v
# No external services needed — all network calls are mocked.

import asyncio
import hashlib
import json
import sys
import os
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.language_detector import LanguageDetector, Language
from agent.conversation_flow import (
    ConversationFlowEngine, ConversationContext, NudgeType
)
from nudge.dropout_risk import DropoutRiskModel, _decay_rate
from experiments.framework import ExperimentFramework, Arm, Experiment


# ── Language Detection Tests ──────────────────────────────────────────────

class TestLanguageDetector(unittest.TestCase):

    def setUp(self):
        self.det = LanguageDetector()

    def test_detect_hindi_devanagari(self):
        result = self.det.detect("नमस्ते, मैं ठीक हूँ")
        self.assertEqual(result.language, Language.HINDI)
        self.assertGreater(result.confidence, 0.6)

    def test_detect_punjabi_gurmukhi(self):
        result = self.det.detect("ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ")
        self.assertEqual(result.language, Language.PUNJABI)
        self.assertGreater(result.confidence, 0.6)

    def test_detect_hindi_romanised(self):
        result = self.det.detect("haan mujhe padhai karni hai theek hai")
        self.assertEqual(result.language, Language.HINDI)

    def test_detect_marathi_romanised(self):
        result = self.det.detect("ho mala shikayche ahe chan")
        self.assertEqual(result.language, Language.MARATHI)

    def test_code_switching_detected(self):
        result = self.det.detect("haan मुझे याद है the assignment")
        self.assertTrue(result.is_code_switched)

    def test_empty_text_returns_fallback(self):
        result = self.det.detect("", fallback=Language.HINDI)
        self.assertEqual(result.language, Language.HINDI)
        self.assertEqual(result.confidence, 0.0)

    def test_numbers_only_returns_fallback(self):
        result = self.det.detect("12345", fallback=Language.MARATHI)
        self.assertEqual(result.language, Language.MARATHI)

    def test_get_tts_voice_hindi(self):
        voice = self.det.get_tts_voice(Language.HINDI, "female")
        self.assertEqual(voice, "meera")

    def test_get_tts_voice_punjabi_male(self):
        voice = self.det.get_tts_voice(Language.PUNJABI, "male")
        self.assertEqual(voice, "gurpreet")

    def test_all_supported_languages_have_voices(self):
        for lang in [Language.HINDI, Language.MARATHI, Language.PUNJABI]:
            for gender in ["male", "female"]:
                voice = self.det.get_tts_voice(lang, gender)
                self.assertIsNotNone(voice)
                self.assertGreater(len(voice), 0)


# ── Conversation Flow Tests ───────────────────────────────────────────────

class TestConversationFlow(unittest.TestCase):

    def setUp(self):
        self.engine = ConversationFlowEngine()
        self.ctx = ConversationContext(
            student_id="STU001",
            student_name="Priya Sharma",
            language=Language.HINDI,
            nudge_type=NudgeType.RETURN_TO_LEARNING,
            current_lesson="Fractions Basics",
            completion_pct=35.0,
            days_inactive=5,
            streak_days=0,
            is_parent_call=False,
            call_attempt_number=1,
        )

    def test_opening_contains_student_name(self):
        opening = self.engine.get_opening(self.ctx)
        self.assertIn("Priya", opening)

    def test_opening_hindi(self):
        opening = self.engine.get_opening(self.ctx)
        # Should contain Hindi greeting
        self.assertIn("Namaste", opening)

    def test_opening_marathi(self):
        self.ctx.language = Language.MARATHI
        opening = self.engine.get_opening(self.ctx)
        self.assertIn("Namaskar", opening)

    def test_opening_punjabi(self):
        self.ctx.language = Language.PUNJABI
        opening = self.engine.get_opening(self.ctx)
        self.assertIn("Sat Sri Akal", opening)

    def test_system_prompt_contains_student_name(self):
        prompt = self.engine.build_system_prompt(self.ctx)
        self.assertIn("Priya Sharma", prompt)

    def test_system_prompt_contains_language(self):
        prompt = self.engine.build_system_prompt(self.ctx)
        self.assertIn("Hindi", prompt)

    def test_system_prompt_contains_context(self):
        prompt = self.engine.build_system_prompt(self.ctx)
        self.assertIn("Fractions Basics", prompt)
        self.assertIn("35", prompt)

    def test_escalation_triggers(self):
        self.assertTrue(self.engine.should_escalate("mujhe bahut pareshaan hoon"))
        self.assertTrue(self.engine.should_escalate("school nahi ja sakta"))
        self.assertFalse(self.engine.should_escalate("haan main padhai karoonga"))

    def test_should_end_call_after_max_turns(self):
        self.ctx.turn_count = 8
        self.assertTrue(self.engine.should_end_call(self.ctx))

    def test_should_end_call_after_commitment(self):
        self.ctx.student_committed = True
        self.assertTrue(self.engine.should_end_call(self.ctx))

    def test_closing_positive_when_committed(self):
        self.ctx.student_committed = True
        closing = self.engine.get_closing(self.ctx)
        self.assertIn("achha", closing.lower())

    def test_fallback_cycles_through_options(self):
        f0 = self.engine.get_fallback(self.ctx)
        self.ctx.consecutive_fallbacks = 1
        f1 = self.engine.get_fallback(self.ctx)
        self.assertNotEqual(f0, f1)

    def test_parent_call_nudge_type(self):
        self.ctx.nudge_type = NudgeType.PARENT_AWARENESS
        self.ctx.is_parent_call = True
        opening = self.engine.get_opening(self.ctx)
        self.assertIsNotNone(opening)
        self.assertGreater(len(opening), 10)

    def test_celebration_nudge(self):
        self.ctx.nudge_type = NudgeType.CELEBRATION
        opening = self.engine.get_opening(self.ctx)
        self.assertIn("badhai", opening.lower())


# ── Dropout Risk Model Tests ──────────────────────────────────────────────

class TestDropoutRiskModel(unittest.TestCase):

    def setUp(self):
        self.model = DropoutRiskModel()

    def _make_progress(self, days_inactive=0, completion=50, sessions=20,
                       avg_mins=15, streak=5, weekly=None):
        p = MagicMock()
        p.days_inactive = days_inactive
        p.completion_pct = completion
        p.total_sessions = sessions
        p.avg_session_minutes = avg_mins
        p.streak_days = streak
        p.weekly_session_counts = weekly or [3, 3, 3, 3, 3, 3, 3, 3]
        return p

    def _make_profile(self, grade=8, gender="female"):
        pr = MagicMock()
        pr.grade = grade
        pr.gender = gender
        return pr

    def test_low_risk_active_student(self):
        progress = self._make_progress(days_inactive=0, completion=80, streak=14)
        profile = self._make_profile()
        result = self.model.score("STU001", progress, profile)
        self.assertLess(result.score, 0.5)
        self.assertIn(result.risk_level, ["low", "medium"])

    def test_high_risk_inactive_student(self):
        progress = self._make_progress(
            days_inactive=14, completion=5, sessions=3,
            avg_mins=2, streak=0, weekly=[5, 4, 3, 2, 1, 0, 0, 0]
        )
        profile = self._make_profile()
        result = self.model.score("STU002", progress, profile)
        self.assertGreater(result.score, 0.5)
        self.assertIn(result.risk_level, ["high", "critical"])

    def test_score_in_valid_range(self):
        for inactive in [0, 3, 7, 14, 30]:
            progress = self._make_progress(days_inactive=inactive)
            profile = self._make_profile()
            result = self.model.score("STU003", progress, profile)
            self.assertGreaterEqual(result.score, 0.0)
            self.assertLessEqual(result.score, 1.0)

    def test_young_student_routes_to_parent(self):
        progress = self._make_progress(days_inactive=5)
        profile = self._make_profile(grade=4)
        result = self.model.score("STU004", progress, profile)
        self.assertEqual(result.recommended_contact, "parent")

    def test_decay_rate_declining_sessions(self):
        weekly = [8, 7, 5, 3, 2, 1, 0, 0]
        rate = _decay_rate(weekly)
        self.assertGreater(rate, 0.05)

    def test_decay_rate_stable_sessions(self):
        weekly = [4, 4, 4, 4, 4, 4, 4, 4]
        rate = _decay_rate(weekly)
        self.assertLess(rate, 0.2)

    def test_online_update_does_not_crash(self):
        features = [0.5, 0.5, 0.3, 0.0, 0.4, 0.0]
        # Should run without exception
        self.model.update_online(features, did_return=True)
        self.model.update_online(features, did_return=False)

    def test_primary_signal_is_string(self):
        progress = self._make_progress(days_inactive=10)
        profile = self._make_profile()
        result = self.model.score("STU005", progress, profile)
        self.assertIsInstance(result.primary_signal, str)
        self.assertGreater(len(result.primary_signal), 0)


# ── Experiment Framework Tests ────────────────────────────────────────────

class TestExperimentFramework(unittest.TestCase):

    def setUp(self):
        self.fw = ExperimentFramework()

    def test_arm_assignment_deterministic(self):
        arm1 = self.fw.assign_arm("STU001", "exp_voice_v1")
        arm2 = self.fw.assign_arm("STU001", "exp_voice_v1")
        self.assertEqual(arm1, arm2)

    def test_different_students_spread_across_arms(self):
        arms_seen = set()
        for i in range(100):
            arm = self.fw.assign_arm(f"STU{i:04d}", "exp_voice_v1")
            arms_seen.add(arm)
        # Should see at least 2 different arms with 100 students
        self.assertGreater(len(arms_seen), 1)

    def test_traffic_split_approximately_correct(self):
        counts = {arm: 0 for arm in Arm}
        n = 1000
        for i in range(n):
            arm = self.fw.assign_arm(f"STU{i:04d}", "exp_voice_v1")
            counts[arm] += 1
        # Voice call should get ~40% ± 5%
        voice_rate = counts[Arm.VOICE_CALL] / n
        self.assertAlmostEqual(voice_rate, 0.40, delta=0.07)

    def test_record_event_stored(self):
        self.fw.record_event("exp_voice_v1", "STU001", "nudged", {"answered": True})
        self.assertEqual(len(self.fw._events), 1)

    def test_summary_report_structure(self):
        # Record some events
        self.fw.record_event("exp_voice_v1", "STU001", "assigned")
        self.fw.record_event("exp_voice_v1", "STU001", "nudged", {"answered": True, "duration_seconds": 90})
        self.fw.record_event("exp_voice_v1", "STU001", "returned", {"completion_delta": 15})
        report = self.fw.get_summary_report("exp_voice_v1")
        self.assertIn("experiment_id", report)
        self.assertIn("arms", report)
        self.assertIn("best_performing_arm", report)

    def test_invalid_traffic_split_raises(self):
        exp = Experiment(
            experiment_id="bad_exp",
            name="Bad",
            description="Bad split",
            arms=[Arm.CONTROL, Arm.VOICE_CALL],
            traffic_split=[0.3, 0.3],   # doesn't sum to 1
            start_date="2025-01-01",
        )
        with self.assertRaises(ValueError):
            self.fw.register_experiment(exp)

    def test_missing_experiment_returns_empty(self):
        report = self.fw.get_summary_report("nonexistent_experiment")
        self.assertEqual(report, {})


# ── Decay Rate Tests ──────────────────────────────────────────────────────

class TestDecayRate(unittest.TestCase):

    def test_complete_dropout(self):
        weekly = [10, 8, 5, 2, 0, 0, 0, 0]
        rate = _decay_rate(weekly)
        self.assertGreater(rate, 0.05)

    def test_growing_engagement(self):
        weekly = [1, 2, 3, 4, 5, 6, 7, 8]
        rate = _decay_rate(weekly)
        self.assertEqual(rate, 0.0)   # no decay when growing

    def test_single_entry_returns_zero(self):
        self.assertEqual(_decay_rate([5]), 0.0)

    def test_empty_returns_zero(self):
        self.assertEqual(_decay_rate([]), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
