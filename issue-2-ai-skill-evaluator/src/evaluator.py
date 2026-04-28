"""
Base evaluator class for rubric-based artifact assessment.
Designed to be extended by model-specific implementations.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import json


@dataclass
class EvaluationResult:
    artifact_id: str
    skill: str
    score: int  # 1-4 rubric scale
    confidence: float
    justification: str
    model_used: str
    cost_inr: Optional[float] = None


class BaseEvaluator(ABC):
    """
    Abstract base class for all skill evaluators.
    Implement this for each model (Gemini baseline, LLaVA, InternVL, etc.)
    """

    def __init__(self, model_name: str, rubric_path: str):
        self.model_name = model_name
        with open(rubric_path, "r", encoding="utf-8") as f:
            self.rubric = json.load(f)

    @abstractmethod
    def evaluate(self, artifact_path: str, skill: str) -> EvaluationResult:
        """
        Evaluate a student artifact against the rubric for a given skill.

        Args:
            artifact_path: Path to the image/text artifact
            skill: One of ['creativity', 'critical_thinking', 'problem_solving', 'agency']

        Returns:
            EvaluationResult with score, confidence, and justification
        """
        raise NotImplementedError

    def get_rubric_descriptors(self, skill: str) -> dict:
        """Return rubric level descriptors for the given skill."""
        return {level["score"]: level["descriptor"] for level in self.rubric["levels"]}

    def build_prompt(self, skill: str) -> str:
        """Build a structured evaluation prompt from the rubric."""
        descriptors = self.get_rubric_descriptors(skill)
        prompt = f"Evaluate the student artifact for the skill: {skill.upper()}\n\n"
        prompt += "Scoring rubric:\n"
        for score, desc in descriptors.items():
            prompt += f"  Score {score}: {desc}\n"
        prompt += "\nProvide: (1) score (1-4), (2) confidence (0-1), (3) brief justification."
        return prompt
