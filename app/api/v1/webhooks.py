"""
Inbound webhook router.

Handles call events from VAPI, Twilio, and WhatsApp.
Each provider adapter normalises its payload into a WebhookPayload
before the shared handler processes it.
"""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status

from app.models.schemas import WebhookPayload

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.post(
    "/voice",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Inbound voice event webhook",
    description=(
        "Receives normalised call events (transcript, call.ended, etc.) "
        "from VAPI or Twilio. The payload is validated and handed off to the "
        "conversation service asynchronously."
    ),
)
async def voice_webhook(
    payload: WebhookPayload,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    """Accept and queue a voice webhook event for processing."""
    logger.info(
        "webhook.voice.received",
        provider=payload.provider,
        event_type=payload.event_type,
        call_id=payload.call_id,
    )
    # TODO (Part 3): wire to ConversationService
    background_tasks.add_task(_handle_voice_event, payload)
    return {"status": "accepted", "call_id": payload.call_id}


@router.post(
    "/whatsapp",
    status_code=status.HTTP_200_OK,
    summary="Inbound WhatsApp message webhook",
)
async def whatsapp_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    """
    Meta WhatsApp webhook.

    Meta requires a 200 response within 20 seconds; heavy processing is
    deferred to a background task.
    """
    body = await request.json()
    logger.info("webhook.whatsapp.received", body_keys=list(body.keys()))
    # TODO (Part 3): parse and route WhatsApp events
    background_tasks.add_task(_handle_whatsapp_event, body)
    return {"status": "accepted"}


@router.get(
    "/whatsapp",
    summary="Meta webhook verification",
    include_in_schema=False,
)
async def whatsapp_verify(request: Request) -> int:
    """
    Respond to Meta's hub.challenge verification request.

    https://developers.facebook.com/docs/graph-api/webhooks/getting-started
    """
    from app.core.config import settings  # local import to avoid circular

    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == settings.META_VERIFY_TOKEN:
        logger.info("webhook.whatsapp.verified")
        return int(challenge or 0)

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Verification failed")


# ── Background task stubs (replaced in Part 3) ────────────────────────────────


async def _handle_voice_event(payload: WebhookPayload) -> None:
    """Stub: process a normalised voice event."""
    logger.debug("voice_event.stub", event_type=payload.event_type)


async def _handle_whatsapp_event(body: dict[str, Any]) -> None:
    """Stub: process a raw WhatsApp event body."""
    logger.debug("whatsapp_event.stub", keys=list(body.keys()))
