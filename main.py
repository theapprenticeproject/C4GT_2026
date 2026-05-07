# main.py — FastAPI application entry point
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
# IIT Jammu, B.Tech CSE 2024-2028

import asyncio
import hashlib
import hmac
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import uvicorn
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional

from config import get_config
from nudge.orchestrator import NudgeOrchestrator
from experiments.framework import experiment_framework, Arm
from agent.language_detector import detector, Language

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("tap.main")

cfg = get_config()
orchestrator = NudgeOrchestrator()
scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")


# ── Scheduler jobs ─────────────────────────────────────────────────────────

async def _scheduled_batch_nudge():
    """Run every morning at 10 AM and evening at 6 PM IST."""
    logger.info("Scheduled batch nudge starting...")
    result = await orchestrator.run_batch(max_concurrent=10)
    logger.info("Batch nudge complete: %s", result)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    scheduler.add_job(
        _scheduled_batch_nudge,
        "cron",
        hour="10,18",
        minute=0,
        id="batch_nudge",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("TAP Voice Agent started. Scheduler running.")
    yield
    # Shutdown
    scheduler.shutdown()
    logger.info("TAP Voice Agent shutting down.")


# ── FastAPI app ────────────────────────────────────────────────────────────

app = FastAPI(
    title="TAP Multilingual Voice Agent",
    description=(
        "AI-powered multilingual voice agent for student re-engagement. "
        "Built for The Apprentice Project (TAP) government school deployments. "
        "Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ──────────────────────────────────────────────

class NudgeRequest(BaseModel):
    student_id: str
    force: bool = False     # bypass rate limit (for testing)


class BatchNudgeRequest(BaseModel):
    inactivity_days: int = 3
    max_concurrent: int = 5


class ExperimentReportRequest(BaseModel):
    experiment_id: str = "exp_voice_v1"


# ── VAPI webhook ──────────────────────────────────────────────────────────

@app.post("/webhook/vapi")
async def vapi_webhook(request: Request, background_tasks: BackgroundTasks):
    """VAPI sends call events here: call-started, transcript, call-ended."""
    body = await request.body()

    # Verify webhook signature
    sig = request.headers.get("x-vapi-signature", "")
    expected = hmac.new(
        cfg.vapi.webhook_secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()
    if sig and not hmac.compare_digest(sig, expected):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    payload = json.loads(body)
    event_type = payload.get("message", {}).get("type", "")
    call = payload.get("message", {}).get("call", {})
    metadata = call.get("metadata", {})
    student_id = metadata.get("student_id")

    logger.info("VAPI webhook: %s for student %s", event_type, student_id)

    if event_type == "end-of-call-report":
        report = payload.get("message", {})
        transcript = report.get("transcript", "")
        duration = report.get("durationSeconds", 0)
        ended_reason = report.get("endedReason", "")

        # Detect if student committed to logging in
        commitment_phrases = [
            "haan", "ho", "haan ji", "theek hai", "zaroor", "abhi",
            "okay", "yes", "karenge", "karoonga", "karoongi",
        ]
        student_committed = any(p in transcript.lower() for p in commitment_phrases)

        # Record in experiment framework
        if student_id:
            background_tasks.add_task(
                experiment_framework.record_event,
                "exp_voice_v1",
                student_id,
                "nudged",
                {
                    "answered": ended_reason != "customer-did-not-answer",
                    "duration_seconds": duration,
                    "is_parent_call": metadata.get("is_parent_call", False),
                    "student_committed": student_committed,
                }
            )

    elif event_type == "transcript":
        # Real-time: check for escalation triggers
        utterance = payload.get("message", {}).get("transcript", "")
        if student_id and utterance:
            result = detector.detect(utterance)
            logger.debug(
                "Detected language in call: %s (%.2f confidence)",
                result.language, result.confidence
            )

    return JSONResponse({"status": "ok"})


# ── Frappe LMS webhook (student logs in after nudge) ──────────────────────

@app.post("/webhook/lms/login")
async def lms_login_webhook(request: Request, background_tasks: BackgroundTasks):
    """Frappe fires this when a student opens the TAP app.

    Used to measure return-to-learning rate (our primary metric).
    """
    payload = await request.json()
    student_id = payload.get("student_id")
    if not student_id:
        return JSONResponse({"status": "ignored"})

    logger.info("Student logged in after nudge: %s", student_id)

    # Record return event in experiment
    background_tasks.add_task(
        experiment_framework.record_event,
        "exp_voice_v1",
        student_id,
        "returned",
        {
            "completion_delta": payload.get("completion_delta", 0),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )

    # Update Frappe record
    background_tasks.add_task(
        orchestrator._lms.update_student_engagement,
        student_id,
        True,
    )

    return JSONResponse({"status": "recorded"})


# ── REST API endpoints ─────────────────────────────────────────────────────

@app.post("/api/nudge/student")
async def nudge_student(req: NudgeRequest, background_tasks: BackgroundTasks):
    """Trigger a nudge for a specific student."""
    background_tasks.add_task(orchestrator.nudge_student, req.student_id)
    return JSONResponse({
        "status": "queued",
        "student_id": req.student_id,
        "message": "Nudge pipeline started in background",
    })


@app.post("/api/nudge/batch")
async def batch_nudge(req: BatchNudgeRequest, background_tasks: BackgroundTasks):
    """Trigger batch nudge for all at-risk students."""
    background_tasks.add_task(orchestrator.run_batch, req.max_concurrent)
    return JSONResponse({
        "status": "queued",
        "message": f"Batch nudge started (max_concurrent={req.max_concurrent})",
    })


@app.get("/api/experiments/report")
async def experiment_report(experiment_id: str = "exp_voice_v1"):
    """Get A/B experiment metrics report."""
    report = experiment_framework.get_summary_report(experiment_id)
    if not report:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return JSONResponse(report)


@app.get("/api/health")
async def health():
    return JSONResponse({
        "status": "healthy",
        "service": "TAP Multilingual Voice Agent",
        "author": "Dashpreet Singh <dashpreetsinghhanda@gmail.com>",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "supported_languages": ["Hindi (hi)", "Marathi (mr)", "Punjabi (pa)"],
        "scheduler_running": scheduler.running,
    })


@app.post("/api/detect-language")
async def detect_language(request: Request):
    """Debug endpoint: detect language from text."""
    body = await request.json()
    text = body.get("text", "")
    result = detector.detect(text)
    return JSONResponse({
        "text": text,
        "language": result.language,
        "confidence": result.confidence,
        "script": result.script,
        "is_code_switched": result.is_code_switched,
    })


# ── Entry point ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=cfg.host,
        port=cfg.port,
        reload=cfg.debug,
        log_level="info",
    )
