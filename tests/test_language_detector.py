"""Tests for the language detection service."""

from __future__ import annotations

import pytest

from app.models.schemas import Language
from app.services.language_detector import LanguageDetector


@pytest.fixture
def detector() -> LanguageDetector:
    return LanguageDetector()


# ── Script-based detection ─────────────────────────────────────────────────────


def test_detects_gurmukhi_as_punjabi(detector: LanguageDetector) -> None:
    assert detector.detect("ਮੈਨੂੰ ਪੜ੍ਹਨਾ ਪਸੰਦ ਹੈ") == Language.PUNJABI


def test_detects_devanagari_as_hindi(detector: LanguageDetector) -> None:
    assert detector.detect("नमस्ते, मुझे मदद चाहिए") == Language.HINDI


def test_detects_marathi_keyword(detector: LanguageDetector) -> None:
    assert detector.detect("मला मराठी बोलायचे आहे") == Language.MARATHI


def test_detects_english_fallback(detector: LanguageDetector) -> None:
    assert detector.detect("Hello, I need help with my course") == Language.ENGLISH


def test_empty_string_returns_fallback(detector: LanguageDetector) -> None:
    assert detector.detect("", fallback=Language.HINDI) == Language.HINDI


def test_whitespace_only_returns_fallback(detector: LanguageDetector) -> None:
    assert detector.detect("   ") == Language.ENGLISH


# ── BCP-47 hint parsing ────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "hint,expected",
    [
        ("hi-IN", Language.HINDI),
        ("hi", Language.HINDI),
        ("mr-IN", Language.MARATHI),
        ("pa-IN", Language.PUNJABI),
        ("en-US", Language.ENGLISH),
        ("en", Language.ENGLISH),
    ],
)
def test_detect_from_hint(
    detector: LanguageDetector, hint: str, expected: Language
) -> None:
    assert detector.detect_from_hint(hint) == expected


def test_detect_from_hint_unknown(detector: LanguageDetector) -> None:
    assert detector.detect_from_hint("fr-FR") is None


def test_detect_from_hint_none(detector: LanguageDetector) -> None:
    assert detector.detect_from_hint(None) is None
