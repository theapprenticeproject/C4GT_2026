"""
Centralised configuration via Pydantic-Settings.

All secrets and runtime tunables are injected through environment
variables. Never hardcode values here — use `.env` (git-ignored) or
`.env.example` (committed) as reference.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # ── App identity ───────────────────────────────────────────────────────────
    APP_NAME: str = "tap-voice-agent"
    VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"  # development | staging | production
    DEBUG: bool = False

    # ── Server ─────────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 1

    # ── CORS ───────────────────────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = ["*"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",")]
        return value

    # ── Logging ────────────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # json | console

    # ── VAPI (voice platform) — mock by default ────────────────────────────────
    VAPI_API_KEY: str = ""
    VAPI_BASE_URL: AnyHttpUrl = AnyHttpUrl("https://api.vapi.ai")
    VAPI_PHONE_NUMBER_ID: str = ""

    # ── Twilio (fallback calling) — mock by default ────────────────────────────
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""

    # ── WhatsApp / Meta ────────────────────────────────────────────────────────
    META_WHATSAPP_TOKEN: str = ""
    META_PHONE_NUMBER_ID: str = ""
    META_VERIFY_TOKEN: str = "tap_verify_token"

    # ── TAP LMS (Frappe) ───────────────────────────────────────────────────────
    TAP_LMS_BASE_URL: AnyHttpUrl = AnyHttpUrl("https://lms.theapprenticeproject.org")
    TAP_LMS_API_KEY: str = ""
    TAP_LMS_API_SECRET: str = ""
    TAP_LMS_USE_MOCK: bool = True  # flip to False when real creds are available

    # ── Language detection ─────────────────────────────────────────────────────
    DEFAULT_LANGUAGE: str = "en"
    SUPPORTED_LANGUAGES: list[str] = ["hi", "mr", "pa", "en"]

    # ── Engagement / nudging ───────────────────────────────────────────────────
    NUDGE_INACTIVITY_DAYS: int = 3  # days of LMS inactivity before nudge
    NUDGE_MAX_PER_WEEK: int = 2  # max calls per learner per week

    # ── Metrics / experiments ──────────────────────────────────────────────────
    ENABLE_METRICS: bool = True
    METRICS_EXPORT_INTERVAL: int = 60  # seconds
    
    # ── Caching ────────────────────────────────────────────────────────────────
    CACHE_TTL: int = 300  # 5 minutes default
    CACHE_MAX_SIZE: int = 1024

    # ── Database (optional — for experiment logs) ──────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./tap_agent.db"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton Settings instance."""
    return Settings()


# Module-level singleton for convenient import
settings: Settings = get_settings()
