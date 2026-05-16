"""
TAP Voice Agent — FastAPI application factory.

This module wires together all routers, middleware, and lifespan
events. It is intentionally thin: business logic lives in services/.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.v1 import dashboard, health, language, nudge, webhooks
from app.models.schemas import HealthResponse
from app.core.config import settings
from app.core.logging import configure_logging

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup → yield → shutdown."""
    configure_logging()
    logger.info(
        "tap_voice_agent.startup",
        environment=settings.ENVIRONMENT,
        version=settings.VERSION,
    )
    yield
    logger.info("tap_voice_agent.shutdown")


def create_app() -> FastAPI:
    """Application factory — returns a configured FastAPI instance."""
    app = FastAPI(
        title="TAP Voice Agent API",
        description=(
            "Multilingual Voice Agent for Student Engagement and Learning Nudges "
            "— The Apprentice Project (C4GT 2026)"
        ),
        version=settings.VERSION,
        docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
        redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
        lifespan=lifespan,
    )

    # ── Middleware ─────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Prometheus metrics ─────────────────────────────────────────────────────
    Instrumentator(
        should_group_status_codes=True,
        excluded_handlers=["/health", "/metrics"],
    ).instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def root() -> str:
        """Browser-friendly landing — JSON at /health is easy to miss in some viewers."""
        return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Dhwani — TAP Voice Agent API</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 42rem; margin: 2rem auto; padding: 0 1rem;
           background: #f8fafc; color: #0f172a; line-height: 1.5; }
    h1 { font-size: 1.5rem; }
    a { color: #2563eb; }
    pre { background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 1rem;
          overflow-x: auto; font-size: 0.875rem; }
    .ok { color: #059669; font-weight: 600; }
  </style>
</head>
<body>
  <h1>Dhwani API is running</h1>
  <p class="ok">If you see this page, the backend is up.</p>
  <ul>
    <li><a href="/docs">Swagger UI</a> — test all endpoints here</li>
    <li><a href="/health">/health</a> — JSON status</li>
    <li><a href="/api/v1/dashboard/overview">/api/v1/dashboard/overview</a></li>
  </ul>
  <p>Live health check:</p>
  <pre id="health">Loading…</pre>
  <script>
    fetch("/health").then(r => r.json()).then(d => {
      document.getElementById("health").textContent = JSON.stringify(d, null, 2);
    }).catch(e => {
      document.getElementById("health").textContent = "Error: " + e;
    });
  </script>
</body>
</html>"""

    # ── Routers ────────────────────────────────────────────────────────────────
    app.include_router(health.router, prefix="/health", tags=["Health"])
    app.include_router(webhooks.router, prefix="/api/v1/webhooks", tags=["Webhooks"])
    app.include_router(nudge.router, prefix="/api/v1/nudge", tags=["Nudge"])
    app.include_router(dashboard.router, prefix="/api/v1/dashboard", tags=["Dashboard"])
    app.include_router(language.router, prefix="/api/v1/language", tags=["Language"])

    return app


app: FastAPI = create_app()
