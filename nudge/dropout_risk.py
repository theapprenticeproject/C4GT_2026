# nudge/dropout_risk.py — Lightweight dropout risk scorer
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
#
# Uses a logistic regression model trained on LMS behavioral signals.
# Intentionally lightweight — runs on the server without GPU.
# Falls back to rule-based scoring if model isn't trained yet.

import json
import logging
import math
import os
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger("tap.nudge")

MODEL_PATH = os.path.join(os.path.dirname(__file__), "risk_model_weights.json")


@dataclass
class RiskScore:
    student_id: str
    score: float                    # 0.0 (safe) → 1.0 (about to drop out)
    risk_level: str                 # "low" | "medium" | "high" | "critical"
    primary_signal: str             # what drove the score
    recommended_channel: str        # "voice_call" | "whatsapp_voice" | "sms"
    recommended_contact: str        # "student" | "parent"
    call_time_window: str           # "morning" | "afternoon" | "evening"


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _decay_rate(weekly_counts: list[int]) -> float:
    """Measure how fast engagement is dropping week-over-week.

    Returns a value 0 (no decay) to 1 (complete dropout trajectory).
    Uses exponential smoothing on the delta sequence.
    """
    if len(weekly_counts) < 2:
        return 0.0
    deltas = [weekly_counts[i] - weekly_counts[i - 1]
              for i in range(1, len(weekly_counts))]
    # Exponentially weight recent weeks more
    alpha = 0.4
    smoothed = deltas[0]
    for d in deltas[1:]:
        smoothed = alpha * d + (1 - alpha) * smoothed
    # Negative smoothed delta = decaying engagement
    return min(1.0, max(0.0, -smoothed / 5.0))


class DropoutRiskModel:
    """Logistic regression over 6 behavioral features.

    Features:
      f0: days_inactive (normalised to 0-1 over 30-day window)
      f1: completion_pct inverse (1 - completion / 100)
      f2: engagement decay rate (week-over-week session count delta)
      f3: avg_session_minutes below threshold (< 5 min = low engagement)
      f4: streak_days inverse (0 streak = 1.0)
      f5: total_sessions below threshold (< 10 = new + at-risk)

    Weights are pre-set from domain knowledge and updated online
    as outcome data (did_return_after_nudge) accumulates.
    """

    DEFAULT_WEIGHTS = [0.8, 0.4, 1.2, 0.5, 0.6, 0.3]
    DEFAULT_BIAS = -1.5

    def __init__(self):
        self.weights = self.DEFAULT_WEIGHTS[:]
        self.bias = self.DEFAULT_BIAS
        self._load_weights()

    def _load_weights(self):
        if os.path.exists(MODEL_PATH):
            try:
                with open(MODEL_PATH) as f:
                    data = json.load(f)
                self.weights = data.get("weights", self.DEFAULT_WEIGHTS)
                self.bias = data.get("bias", self.DEFAULT_BIAS)
                logger.info("Loaded risk model weights from %s", MODEL_PATH)
            except Exception as e:
                logger.warning("Could not load risk model: %s — using defaults", e)

    def save_weights(self):
        with open(MODEL_PATH, "w") as f:
            json.dump({"weights": self.weights, "bias": self.bias}, f)

    def _extract_features(self, progress) -> list[float]:
        f0 = min(1.0, progress.days_inactive / 30.0)
        f1 = 1.0 - min(1.0, progress.completion_pct / 100.0)
        f2 = _decay_rate(progress.weekly_session_counts)
        f3 = 1.0 if progress.avg_session_minutes < 5.0 else 0.0
        f4 = 1.0 if progress.streak_days == 0 else max(0.0, 1.0 - progress.streak_days / 14.0)
        f5 = 1.0 if progress.total_sessions < 10 else 0.0
        return [f0, f1, f2, f3, f4, f5]

    def score(self, student_id: str, progress, profile) -> RiskScore:
        features = self._extract_features(progress)
        logit = self.bias + sum(w * f for w, f in zip(self.weights, features))
        risk = _sigmoid(logit)

        # Risk level bands
        if risk >= 0.85:
            level = "critical"
        elif risk >= 0.65:
            level = "high"
        elif risk >= 0.40:
            level = "medium"
        else:
            level = "low"

        # Primary signal — which feature drove the score most
        weighted = [w * f for w, f in zip(self.weights, features)]
        signals = [
            "extended inactivity", "low course completion",
            "declining weekly sessions", "very short sessions",
            "no active streak", "new learner with low activity"
        ]
        primary_signal = signals[weighted.index(max(weighted))]

        # Channel recommendation
        if risk >= 0.65:
            channel = "voice_call"
        elif risk >= 0.40:
            channel = "whatsapp_voice"
        else:
            channel = "sms"

        # Student vs parent routing
        import datetime
        hour = datetime.datetime.now().hour
        contact = "parent" if (hour >= 18 or profile.grade <= 6) else "student"

        # Call time window
        if 9 <= hour < 13:
            time_window = "morning"
        elif 13 <= hour < 17:
            time_window = "afternoon"
        else:
            time_window = "evening"

        return RiskScore(
            student_id=student_id,
            score=round(risk, 4),
            risk_level=level,
            primary_signal=primary_signal,
            recommended_channel=channel,
            recommended_contact=contact,
            call_time_window=time_window,
        )

    def update_online(self, features: list[float], did_return: bool, lr: float = 0.01):
        """Online logistic regression update (SGD step).

        Called after each nudge outcome is known (did student return?).
        This lets the model improve over time without full retraining.
        """
        logit = self.bias + sum(w * f for w, f in zip(self.weights, features))
        pred = _sigmoid(logit)
        label = 1.0 if not did_return else 0.0  # 1 = dropout risk confirmed
        error = pred - label
        for i in range(len(self.weights)):
            self.weights[i] -= lr * error * features[i]
        self.bias -= lr * error
        self.save_weights()


# Module-level singleton
risk_model = DropoutRiskModel()
