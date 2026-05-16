"""Language detection API (Module 1)."""

from __future__ import annotations

from fastapi import APIRouter

from app.models.schemas import Language, LanguageDetectRequest, LanguageDetectResponse
from app.services.language_detector import LanguageDetector

router = APIRouter()
_detector = LanguageDetector()

_LABELS: dict[Language, str] = {
    Language.HINDI: "Hindi (हिंदी)",
    Language.MARATHI: "Marathi (मराठी)",
    Language.PUNJABI: "Punjabi (ਪੰਜਾਬੀ)",
    Language.ENGLISH: "English",
}


def _confidence(text: str, detected: Language) -> float:
    if not text.strip():
        return 0.0
    if detected == Language.ENGLISH:
        return 0.55
    return 0.92


@router.post(
    "/detect",
    response_model=LanguageDetectResponse,
    summary="Detect language from utterance text",
)
async def detect_language(body: LanguageDetectRequest) -> LanguageDetectResponse:
    """Heuristic STT-transcript language routing for hi / mr / pa / en."""
    detected = _detector.detect(body.text, fallback=body.fallback)
    return LanguageDetectResponse(
        language=detected,
        language_label=_LABELS[detected],
        confidence=_confidence(body.text, detected),
    )
