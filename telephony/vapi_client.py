# telephony/vapi_client.py — VAPI voice agent orchestration
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
#
# VAPI handles: SIP trunking, WebRTC, call state, STT/TTS pipeline.
# We send it a structured assistant config and it runs the call.

import httpx
import logging
from dataclasses import dataclass
from typing import Optional

from config import get_config
from agent.language_detector import Language, SARVAM_VOICES
from agent.conversation_flow import ConversationContext, flow_engine

logger = logging.getLogger("tap.telephony")


@dataclass
class CallResult:
    call_id: str
    status: str             # "queued" | "ringing" | "answered" | "no-answer" | "failed"
    phone_number: str
    duration_seconds: int = 0
    transcript: str = ""
    error: Optional[str] = None


class VAPIClient:
    """Async client for VAPI voice agent API.

    Each outbound call creates a VAPI Assistant on the fly with:
      - Sarvam AI STT (Indic-native, better accent handling than Whisper)
      - LLM (GPT-4o-mini) with Didi system prompt
      - Sarvam AI TTS (natural Indic voices per language)
      - Our webhook for real-time transcript + outcome logging
    """

    def __init__(self):
        cfg = get_config()
        self._vapi_cfg = cfg.vapi
        self._sarvam_cfg = cfg.sarvam
        self._llm_cfg = cfg.llm
        self._base = self._vapi_cfg.base_url

    def _build_assistant_config(self, ctx: ConversationContext) -> dict:
        """Build VAPI assistant payload for a single call."""
        voice_id = SARVAM_VOICES.get(ctx.language, SARVAM_VOICES[Language.HINDI])
        voice_id = voice_id.get("female", "meera")

        system_prompt = flow_engine.build_system_prompt(ctx)
        opening = flow_engine.get_opening(ctx)

        # Sarvam language codes for VAPI
        sarvam_lang_codes = {
            Language.HINDI: "hi-IN",
            Language.MARATHI: "mr-IN",
            Language.PUNJABI: "pa-IN",
        }
        lang_code = sarvam_lang_codes.get(ctx.language, "hi-IN")

        return {
            "name": f"Didi-{ctx.student_id}",
            "firstMessage": opening,
            "model": {
                "provider": "openai",
                "model": self._llm_cfg.model,
                "temperature": self._llm_cfg.temperature,
                "maxTokens": self._llm_cfg.max_tokens,
                "messages": [
                    {"role": "system", "content": system_prompt}
                ],
            },
            "voice": {
                "provider": "custom-voice",
                "voiceId": voice_id,
                # Sarvam TTS via custom provider endpoint
                "customVoiceEndpoint": {
                    "url": f"{self._sarvam_cfg.base_url}/v1/text-to-speech",
                    "headers": {
                        "api-subscription-key": self._sarvam_cfg.api_key
                    },
                    "body": {
                        "target_language_code": lang_code,
                        "speaker": voice_id,
                        "model": self._sarvam_cfg.tts_model,
                        "pace": 0.9,        # slightly slower for clarity
                        "pitch": 0.0,
                        "loudness": 1.2,
                    }
                },
            },
            "transcriber": {
                "provider": "deepgram",    # VAPI native; Sarvam STT via webhook
                "model": "nova-2",
                "language": lang_code,
                "smartFormat": True,
                "keywords": ["TAP", "app", "padhai", "lesson"],
            },
            "endCallFunctionEnabled": True,
            "endCallMessage": flow_engine.get_closing(ctx),
            "maxDurationSeconds": 180,      # 3 min max per call
            "silenceTimeoutSeconds": 8,
            "responseDelaySeconds": 0.5,
            "llmRequestDelaySeconds": 0.1,
            "numWordsToInterruptAssistant": 3,
            "serverUrl": f"{get_config().host}:{get_config().port}/webhook/vapi",
            "serverUrlSecret": self._vapi_cfg.webhook_secret,
            "metadata": {
                "student_id": ctx.student_id,
                "nudge_type": ctx.nudge_type,
                "language": ctx.language,
                "is_parent_call": ctx.is_parent_call,
            },
        }

    async def initiate_call(
        self,
        phone_number: str,
        ctx: ConversationContext,
    ) -> CallResult:
        assistant = self._build_assistant_config(ctx)

        payload = {
            "assistant": assistant,
            "phoneNumberId": self._vapi_cfg.phone_number_id,
            "customer": {
                "number": phone_number,
                "name": ctx.student_name,
            },
        }

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                r = await client.post(
                    f"{self._base}/call/phone",
                    headers={
                        "Authorization": f"Bearer {self._vapi_cfg.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                r.raise_for_status()
                data = r.json()
                logger.info(
                    "Call initiated: %s → %s (call_id=%s)",
                    ctx.student_id, phone_number, data.get("id")
                )
                return CallResult(
                    call_id=data.get("id", ""),
                    status=data.get("status", "queued"),
                    phone_number=phone_number,
                )
            except httpx.HTTPStatusError as e:
                logger.error("VAPI call failed: %s — %s", e.response.status_code, e.response.text)
                return CallResult(
                    call_id="",
                    status="failed",
                    phone_number=phone_number,
                    error=str(e),
                )
            except Exception as e:
                logger.error("VAPI unexpected error: %s", e)
                return CallResult(
                    call_id="",
                    status="failed",
                    phone_number=phone_number,
                    error=str(e),
                )

    async def get_call_status(self, call_id: str) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.get(
                    f"{self._base}/call/{call_id}",
                    headers={"Authorization": f"Bearer {self._vapi_cfg.api_key}"},
                )
                r.raise_for_status()
                return r.json()
            except Exception as e:
                logger.error("Failed to get call status for %s: %s", call_id, e)
                return {}

    async def end_call(self, call_id: str) -> bool:
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.delete(
                    f"{self._base}/call/{call_id}",
                    headers={"Authorization": f"Bearer {self._vapi_cfg.api_key}"},
                )
                return r.status_code == 200
            except Exception as e:
                logger.error("Failed to end call %s: %s", call_id, e)
                return False
