"""
Language Detection Service.

Detects the language of a learner utterance using simple heuristics
(character-set and keyword matching). Replace with a proper NLP model
(e.g. langdetect, fastText) in Part 3 without changing the interface.
"""

from __future__ import annotations

import re

import structlog
from app.core.memoize import memoize
from app.models.schemas import Language

logger = structlog.get_logger(__name__)

# ── Script / keyword heuristics ────────────────────────────────────────────────

# Devanagari Unicode block: used by Hindi and Marathi
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

# Gurmukhi Unicode block: used by Punjabi
_GURMUKHI_RE = re.compile(r"[\u0A00-\u0A7F]")

# A handful of common Marathi-specific words (romanised, for audio transcripts)
_MARATHI_KEYWORDS = {"मला", "नाही", "आहे", "करायचे", "शाळा", "मराठी"}

# Common Punjabi romanised markers
_PUNJABI_KEYWORDS = {"ਮੈਨੂੰ", "ਨਹੀਂ", "ਹੈ", "ਕਰਨਾ", "ਪੰਜਾਬੀ"}


class LanguageDetector:
    """
    Lightweight heuristic language detector.

    Returns one of: Language.HINDI, Language.MARATHI, Language.PUNJABI,
    Language.ENGLISH (fallback).
    """

    """
    
    @memoize(ttl=600, maxsize=512)
    def detect(self, text: str, fallback: Language = Language.ENGLISH) -> Language:
        """
        Detect the language of *text*.

        Priority order:
        1. Gurmukhi script  → Punjabi
        2. Marathi keywords → Marathi
        3. Devanagari script → Hindi
        4. Fallback         → English

        Args:
            text:     Raw utterance string (ASR transcript or typed input).
            fallback: Language to return when detection is inconclusive.

        Returns:
            A Language enum value.
        """
        if not text or not text.strip():
            logger.debug("lang_detector.empty_text", fallback=fallback)
            return fallback

        # ── Script-based detection ─────────────────────────────────────────────
        if _GURMUKHI_RE.search(text):
            lang = Language.PUNJABI
        elif any(kw in text for kw in _MARATHI_KEYWORDS):
            lang = Language.MARATHI
        elif _DEVANAGARI_RE.search(text):
            # Default Devanagari → Hindi; Marathi check already passed above
            lang = Language.HINDI
        else:
            lang = fallback

        logger.debug("lang_detector.result", detected=lang, text_snippet=text[:40])
        return lang

    def detect_from_hint(self, hint: str | None) -> Language | None:
        """
        Try to parse a BCP-47 language tag from a provider hint.

        Args:
            hint: e.g. "hi-IN", "mr", "pa-IN", "en-US"

        Returns:
            Matched Language or None if unrecognised.
        """
        if not hint:
            return None
        prefix = hint.split("-")[0].lower()
        mapping = {
            "hi": Language.HINDI,
            "mr": Language.MARATHI,
            "pa": Language.PUNJABI,
            "en": Language.ENGLISH,
        }
        result = mapping.get(prefix)
        logger.debug("lang_detector.hint", hint=hint, resolved=result)
        return result
