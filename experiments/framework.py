# experiments/framework.py — A/B experimentation & impact measurement
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
#
# Tracks: return-to-learning rate, completion delta, parent engagement
# Supports: multi-arm experiments (voice vs WhatsApp vs SMS vs control)

import hashlib
import json
import logging
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

logger = logging.getLogger("tap.experiments")


class Arm(str, Enum):
    CONTROL = "control"             # no nudge
    VOICE_CALL = "voice_call"
    WHATSAPP_VOICE = "whatsapp_voice"
    WHATSAPP_TEXT = "whatsapp_text"
    SMS = "sms"


@dataclass
class Experiment:
    experiment_id: str
    name: str
    description: str
    arms: list[Arm]
    traffic_split: list[float]      # must sum to 1.0, one per arm
    start_date: str
    end_date: Optional[str] = None
    is_active: bool = True
    # Primary metric
    primary_metric: str = "return_within_72h"
    # Secondary metrics
    secondary_metrics: list[str] = field(default_factory=lambda: [
        "completion_delta_7d",
        "call_answer_rate",
        "conversation_duration_seconds",
        "parent_engagement_rate",
    ])


@dataclass
class ExperimentEvent:
    experiment_id: str
    student_id: str
    arm: Arm
    event_type: str         # "assigned" | "nudged" | "returned" | "completed_lesson"
    timestamp: str
    metadata: dict = field(default_factory=dict)


@dataclass
class ArmMetrics:
    arm: Arm
    n: int                  # students in this arm
    returned_72h: int       # returned to platform within 72h
    return_rate: float      # returned_72h / n
    avg_completion_delta: float     # completion % change after nudge
    avg_call_duration: float        # seconds (0 for non-voice arms)
    answer_rate: float              # calls answered / calls attempted
    parent_responses: int


class ExperimentFramework:
    """Deterministic A/B assignment + metric aggregation.

    Assignment is deterministic per (student_id, experiment_id) hash
    so the same student always lands in the same arm — no re-randomisation.
    """

    def __init__(self):
        self._experiments: dict[str, Experiment] = {}
        self._events: list[ExperimentEvent] = []   # in prod: write to DB

        # Register default experiment
        self._register_default_experiment()

    def _register_default_experiment(self):
        exp = Experiment(
            experiment_id="exp_voice_v1",
            name="Voice vs WhatsApp vs Control — v1",
            description=(
                "Measure impact of proactive voice calls vs WhatsApp voice notes "
                "vs SMS vs no nudge on 72h return-to-learning rate."
            ),
            arms=[Arm.CONTROL, Arm.VOICE_CALL, Arm.WHATSAPP_VOICE, Arm.WHATSAPP_TEXT],
            traffic_split=[0.25, 0.40, 0.25, 0.10],   # voice call gets most traffic
            start_date=datetime.now(timezone.utc).isoformat(),
            primary_metric="return_within_72h",
        )
        self._experiments[exp.experiment_id] = exp

    def register_experiment(self, exp: Experiment):
        if abs(sum(exp.traffic_split) - 1.0) > 0.001:
            raise ValueError("traffic_split must sum to 1.0")
        if len(exp.arms) != len(exp.traffic_split):
            raise ValueError("arms and traffic_split must have same length")
        self._experiments[exp.experiment_id] = exp
        logger.info("Registered experiment: %s", exp.experiment_id)

    def assign_arm(self, student_id: str, experiment_id: str) -> Arm:
        """Deterministically assign student to an arm using hash bucket."""
        exp = self._experiments.get(experiment_id)
        if not exp or not exp.is_active:
            return Arm.VOICE_CALL   # default if no active experiment

        # Hash (student_id + experiment_id) → [0, 1) bucket
        raw = f"{student_id}:{experiment_id}"
        h = int(hashlib.md5(raw.encode()).hexdigest(), 16)
        bucket = (h % 10000) / 10000.0

        cumulative = 0.0
        for arm, split in zip(exp.arms, exp.traffic_split):
            cumulative += split
            if bucket < cumulative:
                return arm

        return exp.arms[-1]     # should never reach here

    def record_event(
        self,
        experiment_id: str,
        student_id: str,
        event_type: str,
        metadata: Optional[dict] = None,
    ):
        arm = self.assign_arm(student_id, experiment_id)
        event = ExperimentEvent(
            experiment_id=experiment_id,
            student_id=student_id,
            arm=arm,
            event_type=event_type,
            timestamp=datetime.now(timezone.utc).isoformat(),
            metadata=metadata or {},
        )
        self._events.append(event)
        logger.debug("Experiment event: %s / %s / %s", experiment_id, student_id, event_type)

    def compute_metrics(self, experiment_id: str) -> dict[Arm, ArmMetrics]:
        """Aggregate events into per-arm metrics."""
        exp = self._experiments.get(experiment_id)
        if not exp:
            return {}

        # Bucket events per arm
        arm_events: dict[Arm, list[ExperimentEvent]] = {a: [] for a in exp.arms}
        for e in self._events:
            if e.experiment_id == experiment_id:
                arm_events[e.arm].append(e)

        metrics = {}
        for arm in exp.arms:
            events = arm_events[arm]
            assigned = [e for e in events if e.event_type == "assigned"]
            returned = [e for e in events if e.event_type == "returned"]
            nudged = [e for e in events if e.event_type == "nudged"]

            n = len(assigned) or 1
            answer_events = [e for e in nudged if e.metadata.get("answered")]
            durations = [e.metadata.get("duration_seconds", 0) for e in nudged]
            completion_deltas = [e.metadata.get("completion_delta", 0) for e in returned]
            parent_resp = sum(1 for e in nudged if e.metadata.get("is_parent_call"))

            metrics[arm] = ArmMetrics(
                arm=arm,
                n=n,
                returned_72h=len(returned),
                return_rate=len(returned) / n,
                avg_completion_delta=sum(completion_deltas) / len(completion_deltas) if completion_deltas else 0,
                avg_call_duration=sum(durations) / len(durations) if durations else 0,
                answer_rate=len(answer_events) / len(nudged) if nudged else 0,
                parent_responses=parent_resp,
            )

        return metrics

    def get_summary_report(self, experiment_id: str) -> dict:
        metrics = self.compute_metrics(experiment_id)
        exp = self._experiments.get(experiment_id)
        if not exp:
            return {}

        report = {
            "experiment_id": experiment_id,
            "name": exp.name,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "arms": {},
        }

        best_arm = None
        best_rate = -1.0
        for arm, m in metrics.items():
            report["arms"][arm] = asdict(m)
            if m.return_rate > best_rate:
                best_rate = m.return_rate
                best_arm = arm

        report["best_performing_arm"] = best_arm
        report["lift_over_control"] = (
            round(
                (metrics[best_arm].return_rate - metrics[Arm.CONTROL].return_rate)
                / max(metrics[Arm.CONTROL].return_rate, 0.001) * 100,
                1,
            )
            if Arm.CONTROL in metrics and best_arm
            else None
        )

        return report


# Module-level singleton
experiment_framework = ExperimentFramework()
