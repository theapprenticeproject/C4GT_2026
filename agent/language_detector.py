# agent/language_detector.py — Real-time language detection & routing
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
#
# Handles:
#   1. Script-level detection (Devanagari / Gurmukhi / Latin)
#   2. Code-switching mid-sentence (very common in India)
#   3. Language routing to correct STT/TTS voice

import re
import unicodedata
from dataclasses import dataclass
from enum import Enum


class Language(str, Enum):
    HINDI = "hi"
    MARATHI = "mr"
    PUNJABI = "pa"
    UNKNOWN = "unknown"


# Unicode block ranges
_DEVANAGARI_RE = re.compile(r'[\u0900-\u097F]')   # Hindi + Marathi
_GURMUKHI_RE = re.compile(r'[\u0A00-\u0A7F]')     # Punjabi
_LATIN_RE = re.compile(r'[a-zA-Z]')

# Marathi-specific character markers (not in standard Hindi)
_MARATHI_MARKERS = {
    'ळ', 'ऱ', 'ऩ', 'ॉ',   # retroflex + ॉ vowel common in Marathi
}

# Hindi-specific high-frequency words (romanised callers)
_HINDI_ROMAN_WORDS = {
    'haan', 'nahi', 'kya', 'mujhe', 'mera', 'acha', 'theek', 'bahut',
    'padhai', 'school', 'bhai', 'didi', 'sir', 'madam'
}
_MARATHI_ROMAN_WORDS = {
    'ho', 'nako', 'kay', 'mala', 'mazha', 'chan', 'bara', 'khup',
    'shala', 'tai', 'dada', 'bai'
}
_PUNJABI_ROMAN_WORDS = {
    'haan', 'nahi', 'ki', 'menu', 'mera', 'changa', 'theek', 'bahut',
    'pathshala', 'veer', 'penji', 'ji'
}

# Sarvam AI TTS speaker IDs per language + gender
SARVAM_VOICES = {
    Language.HINDI: {
        "female": "meera",    # warm, teacher-like
        "male": "arjun",
    },
    Language.MARATHI: {
        "female": "anushka",
        "male": "rajan",
    },
    Language.PUNJABI: {
        "female": "preet",
        "male": "gurpreet",
    },
}


@dataclass
class DetectionResult:
    language: Language
    confidence: float           # 0.0 – 1.0
    script: str                 # "devanagari" | "gurmukhi" | "latin" | "mixed"
    is_code_switched: bool      # True if sentence mixes scripts
    dominant_script_ratio: float


class LanguageDetector:
    """Fast, script-aware language detector for real-time voice agent use.

    Detection priority:
      1. Script analysis (character-level, instant)
      2. Marathi vs Hindi disambiguation via marker characters
      3. Romanised text → keyword matching
      4. Fallback to student's registered language preference
    """

    def detect(self, text: str, fallback: Language = Language.HINDI) -> DetectionResult:
        if not text or not text.strip():
            return DetectionResult(
                language=fallback,
                confidence=0.0,
                script="unknown",
                is_code_switched=False,
                dominant_script_ratio=0.0,
            )

        deva_chars = len(_DEVANAGARI_RE.findall(text))
        guru_chars = len(_GURMUKHI_RE.findall(text))
        latin_chars = len(_LATIN_RE.findall(text))
        total = deva_chars + guru_chars + latin_chars or 1

        deva_ratio = deva_chars / total
        guru_ratio = guru_chars / total
        latin_ratio = latin_chars / total

        is_code_switched = (
            (deva_ratio > 0.1 and latin_ratio > 0.1) or
            (guru_ratio > 0.1 and latin_ratio > 0.1)
        )

        # ── Script-dominant path ──────────────────────────────────────
        if guru_ratio > 0.3:
            return DetectionResult(
                language=Language.PUNJABI,
                confidence=min(0.95, 0.6 + guru_ratio * 0.4),
                script="gurmukhi",
                is_code_switched=is_code_switched,
                dominant_script_ratio=guru_ratio,
            )

        if deva_ratio > 0.3:
            # Distinguish Marathi from Hindi via marker characters
            marathi_score = sum(1 for ch in text if ch in _MARATHI_MARKERS)
            if marathi_score >= 2:
                lang = Language.MARATHI
                conf = min(0.9, 0.65 + deva_ratio * 0.3)
            else:
                lang = Language.HINDI
                conf = min(0.9, 0.65 + deva_ratio * 0.3)
            return DetectionResult(
                language=lang,
                confidence=conf,
                script="devanagari",
                is_code_switched=is_code_switched,
                dominant_script_ratio=deva_ratio,
            )

        # ── Romanised text path ───────────────────────────────────────
        if latin_ratio > 0.5:
            words = set(text.lower().split())
            hindi_hits = len(words & _HINDI_ROMAN_WORDS)
            marathi_hits = len(words & _MARATHI_ROMAN_WORDS)
            punjabi_hits = len(words & _PUNJABI_ROMAN_WORDS)

            scores = {
                Language.HINDI: hindi_hits,
                Language.MARATHI: marathi_hits,
                Language.PUNJABI: punjabi_hits,
            }
            best = max(scores, key=scores.__getitem__)
            best_score = scores[best]

            if best_score == 0:
                return DetectionResult(
                    language=fallback,
                    confidence=0.3,
                    script="latin",
                    is_code_switched=False,
                    dominant_script_ratio=latin_ratio,
                )

            total_hits = sum(scores.values()) or 1
            return DetectionResult(
                language=best,
                confidence=min(0.8, 0.4 + best_score / total_hits * 0.5),
                script="latin",
                is_code_switched=False,
                dominant_script_ratio=latin_ratio,
            )

        # ── Fallback ─────────────────────────────────────────────────
        return DetectionResult(
            language=fallback,
            confidence=0.3,
            script="mixed",
            is_code_switched=is_code_switched,
            dominant_script_ratio=max(deva_ratio, guru_ratio, latin_ratio),
        )

    def get_tts_voice(
        self,
        language: Language,
        gender: str = "female",
    ) -> str:
        voices = SARVAM_VOICES.get(language, SARVAM_VOICES[Language.HINDI])
        return voices.get(gender, voices["female"])


# Module-level singleton
detector = LanguageDetector()
