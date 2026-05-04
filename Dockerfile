# ── Stage 1: dependency builder ───────────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /build

# Install pip tools
RUN pip install --upgrade pip

# Copy dependency manifests first for layer caching
COPY requirements.txt requirements-dev.txt ./

# Install production deps into /build/venv
RUN python -m venv /build/venv \
    && /build/venv/bin/pip install --no-cache-dir -r requirements.txt


# ── Stage 2: production image ──────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

LABEL org.opencontainers.image.title="TAP Voice Agent" \
      org.opencontainers.image.description="Multilingual Voice Agent — C4GT 2026" \
      org.opencontainers.image.source="https://github.com/SuryaPratapIIIT/C4GT_2026" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/venv/bin:$PATH"

# Non-root user for security
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /build/venv /venv

# Copy application source
COPY app/ ./app/

# Ownership
RUN chown -R appuser:appgroup /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/live')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
