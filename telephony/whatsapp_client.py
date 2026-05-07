# telephony/whatsapp_client.py — WhatsApp voice note fallback
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
#
# When an outbound call is not answered:
#   1. Generate TTS audio via Sarvam AI
#   2. Send as WhatsApp voice note (much higher open rate than text)
#   3. Optionally follow up with a short text if voice note fails

import httpx
import logging
import tempfile
import os
from typing import Optional

from config import get_config
from agent.language_detector import Language, SARVAM_VOICES

logger = logging.getLogger("tap.whatsapp")


class WhatsAppClient:
    """Meta WhatsApp Business API client with Sarvam TTS voice notes."""

    def __init__(self):
        cfg = get_config()
        self._wa = cfg.whatsapp
        self._sarvam = cfg.sarvam
        self._base = self._wa.base_url

    async def _synthesise_audio(
        self,
        text: str,
        language: Language,
    ) -> Optional[bytes]:
        """Call Sarvam TTS and return raw OGG/OPUS bytes for WhatsApp."""
        voice_id = SARVAM_VOICES.get(language, SARVAM_VOICES[Language.HINDI])
        voice_id = voice_id.get("female", "meera")

        lang_codes = {
            Language.HINDI: "hi-IN",
            Language.MARATHI: "mr-IN",
            Language.PUNJABI: "pa-IN",
        }

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                r = await client.post(
                    f"{self._sarvam.base_url}/v1/text-to-speech",
                    headers={"api-subscription-key": self._sarvam.api_key},
                    json={
                        "inputs": [text],
                        "target_language_code": lang_codes.get(language, "hi-IN"),
                        "speaker": voice_id,
                        "model": self._sarvam.tts_model,
                        "pace": 0.9,
                        "enable_preprocessing": True,
                        "speech_sample_rate": 8000,   # telephony quality, smaller file
                    },
                )
                r.raise_for_status()
                data = r.json()
                # Sarvam returns base64-encoded audio
                import base64
                audio_b64 = data.get("audios", [""])[0]
                return base64.b64decode(audio_b64) if audio_b64 else None
            except Exception as e:
                logger.error("Sarvam TTS failed: %s", e)
                return None

    async def _upload_media(self, audio_bytes: bytes, mime_type: str = "audio/ogg") -> Optional[str]:
        """Upload audio to WhatsApp media server, return media_id."""
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                r = await client.post(
                    f"{self._base}/{self._wa.phone_number_id}/media",
                    headers={"Authorization": f"Bearer {self._wa.token}"},
                    files={
                        "file": ("voice_note.ogg", audio_bytes, mime_type),
                        "messaging_product": (None, "whatsapp"),
                    },
                )
                r.raise_for_status()
                return r.json().get("id")
            except Exception as e:
                logger.error("WhatsApp media upload failed: %s", e)
                return None

    async def send_voice_note(
        self,
        phone_number: str,
        text: str,
        language: Language,
        student_name: str,
    ) -> bool:
        """Synthesise text → upload → send as WhatsApp voice note."""
        logger.info("Sending WhatsApp voice note to %s", phone_number)

        audio_bytes = await self._synthesise_audio(text, language)
        if not audio_bytes:
            logger.warning("Audio synthesis failed, falling back to text")
            return await self.send_text_message(phone_number, text, language)

        media_id = await self._upload_media(audio_bytes)
        if not media_id:
            return await self.send_text_message(phone_number, text, language)

        async with httpx.AsyncClient(timeout=15) as client:
            try:
                r = await client.post(
                    f"{self._base}/{self._wa.phone_number_id}/messages",
                    headers={
                        "Authorization": f"Bearer {self._wa.token}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "messaging_product": "whatsapp",
                        "to": phone_number,
                        "type": "audio",
                        "audio": {"id": media_id},
                    },
                )
                r.raise_for_status()
                logger.info("Voice note sent to %s", phone_number)
                return True
            except Exception as e:
                logger.error("WhatsApp voice note send failed: %s", e)
                return False

    async def send_text_message(
        self,
        phone_number: str,
        text: str,
        language: Language,
    ) -> bool:
        """Last-resort text fallback."""
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.post(
                    f"{self._base}/{self._wa.phone_number_id}/messages",
                    headers={
                        "Authorization": f"Bearer {self._wa.token}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "messaging_product": "whatsapp",
                        "to": phone_number,
                        "type": "text",
                        "text": {"body": text},
                    },
                )
                r.raise_for_status()
                return True
            except Exception as e:
                logger.error("WhatsApp text send failed: %s", e)
                return False

    def get_missed_call_message(self, student_name: str, language: Language) -> str:
        """Short text fallback message when voice note also fails."""
        first_name = student_name.split()[0]
        messages = {
            Language.HINDI: (
                f"Namaste {first_name}! Main TAP se Didi hoon. "
                f"Aapko call kiya tha — please TAP app kholo aur padhai continue karo. "
                f"Aap bahut accha kar rahe ho!"
            ),
            Language.MARATHI: (
                f"Namaskar {first_name}! Mi TAP madhoon Didi. "
                f"Tumhala call kela hota — TAP app ugha aani shikane suru kara. "
                f"Tumhi khup chan karat aahat!"
            ),
            Language.PUNJABI: (
                f"Sat Sri Akal {first_name}! Main TAP ton Didi haan. "
                f"Tenu call kita si — TAP app kholo te padhai jaari rakho. "
                f"Tusi bahut changi tarah kar rahe ho!"
            ),
        }
        return messages.get(language, messages[Language.HINDI])
