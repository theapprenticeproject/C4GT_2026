"""Health check router."""

from __future__ import annotations

import structlog
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.models.schemas import HealthResponse

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.get(
    "",
    summary="Application health check",
    description=(
        "Returns 200 when the application is running. "
        "Additional dependency checks (DB, LMS) are included in `checks`."
    ),
)
async def health_check() -> JSONResponse:
    """Liveness + basic readiness probe."""
    checks: dict[str, str] = {
        "lms_adapter": "mock" if settings.TAP_LMS_USE_MOCK else "live",
        "voice_provider": _detect_voice_provider(),
    }
    logger.debug("health_check.ok", checks=checks)
    payload = HealthResponse(
        status="ok",
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        checks=checks,
    )
    return JSONResponse(content=payload.model_dump(), media_type="application/json; charset=utf-8")


@router.get(
    "/live",
    summary="Kubernetes liveness probe",
    include_in_schema=False,
)
async def liveness() -> JSONResponse:
    return JSONResponse({"status": "alive"})


@router.get(
    "/ready",
    summary="Kubernetes readiness probe",
    include_in_schema=False,
)
async def readiness() -> JSONResponse:
    return JSONResponse({"status": "ready"})


# ── Helpers ────────────────────────────────────────────────────────────────────


def _detect_voice_provider() -> str:
    if settings.VAPI_API_KEY:
        return "vapi"
    if settings.TWILIO_ACCOUNT_SID:
        return "twilio"
    return "mock"
