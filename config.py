# config.py — Central configuration for TAP Voice Agent
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com | 2024ucs0087@iitjammu.ac.in>
# IIT Jammu, B.Tech CSE 2024-2028

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class VAPIConfig:
    api_key: str = os.getenv("VAPI_API_KEY", "")
    phone_number_id: str = os.getenv("VAPI_PHONE_NUMBER_ID", "")
    webhook_secret: str = os.getenv("VAPI_WEBHOOK_SECRET", "")
    base_url: str = "https://api.vapi.ai"


@dataclass
class SarvamConfig:
    """Sarvam AI — purpose-built Indic STT/TTS. Far better than Whisper
    for Hindi/Marathi/Punjabi accents in low-resource audio conditions."""
    api_key: str = os.getenv("SARVAM_API_KEY", "")
    base_url: str = "https://api.sarvam.ai"
    stt_model: str = "saarika:v2"        # Sarvam Indic ASR
    tts_model: str = "bulbul:v1"         # Sarvam Indic TTS
    translate_model: str = "mayura:v1"   # Sarvam translation


@dataclass
class WhatsAppConfig:
    token: str = os.getenv("WHATSAPP_TOKEN", "")
    phone_number_id: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    base_url: str = "https://graph.facebook.com/v19.0"


@dataclass
class FrappeConfig:
    """TAP's LMS backend runs on Frappe framework."""
    base_url: str = os.getenv("FRAPPE_BASE_URL", "https://lms.theapprenticeproject.org")
    api_key: str = os.getenv("FRAPPE_API_KEY", "")
    api_secret: str = os.getenv("FRAPPE_API_SECRET", "")


@dataclass
class RedisConfig:
    host: str = os.getenv("REDIS_HOST", "localhost")
    port: int = int(os.getenv("REDIS_PORT", "6379"))
    db: int = 0
    conversation_ttl: int = 86400 * 7   # 7 days — keeps call history per student


@dataclass
class LLMConfig:
    provider: str = "openai"            # openai | anthropic
    model: str = "gpt-4o-mini"          # fast + cheap for structured nudge dialogue
    api_key: str = os.getenv("OPENAI_API_KEY", "")
    temperature: float = 0.4            # low temp — keep agent on-script
    max_tokens: int = 300


@dataclass
class NudgeConfig:
    """Dropout risk thresholds and nudge scheduling."""
    inactivity_days_threshold: int = 3   # call if inactive >= 3 days
    high_risk_inactivity_days: int = 7   # priority call
    max_calls_per_student_per_week: int = 2
    call_hours: tuple = (9, 20)          # 9 AM – 8 PM IST only
    parent_call_hour_threshold: int = 18  # after 6 PM → call parent
    dropout_risk_score_threshold: float = 0.65
    # Channels in priority order
    channel_priority: list = field(default_factory=lambda: [
        "voice_call", "whatsapp_voice_note", "whatsapp_text"
    ])


@dataclass
class AppConfig:
    vapi: VAPIConfig = field(default_factory=VAPIConfig)
    sarvam: SarvamConfig = field(default_factory=SarvamConfig)
    whatsapp: WhatsAppConfig = field(default_factory=WhatsAppConfig)
    frappe: FrappeConfig = field(default_factory=FrappeConfig)
    redis: RedisConfig = field(default_factory=RedisConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    nudge: NudgeConfig = field(default_factory=NudgeConfig)

    # Server
    host: str = "0.0.0.0"
    port: int = int(os.getenv("PORT", "8000"))
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"

    # Agent persona — "Didi" for female voice, warm teacher-like tone
    agent_name: str = "Didi"
    agent_persona: str = (
        "You are Didi, a warm and encouraging learning companion for students "
        "in government schools across India. You speak in simple, friendly Hindi, "
        "Marathi, or Punjabi based on the student's preference. Your goal is to "
        "gently encourage students to continue their learning journey. You never "
        "scold or lecture — you celebrate small progress and make learning feel "
        "safe and achievable."
    )

    supported_languages: list = field(default_factory=lambda: [
        "hi",  # Hindi
        "mr",  # Marathi
        "pa",  # Punjabi
    ])


# Singleton
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = AppConfig()
    return _config
