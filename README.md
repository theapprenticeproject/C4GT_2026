# TAP Multilingual Voice Agent (C4GT 2026)

This repository contains the prototype for **The Apprentice Project's (TAP)** multilingual voice agent, built as part of Code For GovTech (C4GT) 2026. The agent automates student engagement and learning nudges via outbound phone calls and handles inbound voice and WhatsApp interactions.

## Architecture

The project is built with a modular architecture using **FastAPI** (Python 3.11):
- **Core APIs**: `app/api/` handles inbound webhooks from voice providers (VAPI, Twilio) and WhatsApp.
- **Services**: `app/services/` contains business logic like the `NudgeEngine` and `LanguageDetector`.
- **Adapters**: `app/adapters/` abstractions over external dependencies (like the Frappe LMS). A `MockLMSAdapter` is provided for local testing without external credentials.
- **Models**: `app/models/` contains Pydantic schemas standardising the domain shapes.

## Local Setup

### Prerequisites
- Python 3.11+
- [Poetry](https://python-poetry.org/) (recommended) or `pip`
- Docker & Docker Compose (for full stack run)

### 1. Environment Configuration

Copy the example environment file:
```bash
cp .env.example .env
```
Update `.env` with any relevant local configuration. For standard local dev, the defaults (which use mock providers) are sufficient.

### 2. Running without Docker (Development)

Install dependencies using Poetry:
```bash
poetry install
```

Or using pip:
```bash
pip install -r requirements.txt -r requirements-dev.txt
```

Start the FastAPI server:
```bash
poetry run uvicorn app.main:app --reload --port 8000
```

Access the API documentation at:
- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### 3. Running with Docker Compose

To spin up the API along with Redis and an observability stack (Prometheus/Grafana):

```bash
docker-compose --profile observability up -d --build
```
- API: [http://localhost:8000](http://localhost:8000)
- Prometheus: [http://localhost:9090](http://localhost:9090)
- Grafana: [http://localhost:3000](http://localhost:3000) (admin / admin)

## Testing

Run the test suite:
```bash
poetry run pytest
```
Or with test coverage:
```bash
poetry run pytest --cov=app --cov-report=term-missing
```

## Demo UI (Dhwani)

The Next.js frontend includes marketing pages and a live console wired to the API:

```bash
# Terminal 1 — API (restart if an older process is on port 8000)
cd C4GT_2026
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd C4GT_2026/frontend
cp .env.local.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8000
npm install && npm run dev
```

| Route | Purpose |
|-------|---------|
| `/` | Landing page (Dhwani) |
| `/impact` | Field results & KPIs |
| `/dashboard` | Console — KPIs, live calls, LMS/nudge data from API |
| `/students` | Learners + nudge eligibility from `GET /api/v1/dashboard/learners` |

Key API endpoints for your video: `GET /health`, `GET /api/v1/nudge/{id}/plan`, `GET /api/v1/nudge/{id}/voice-plan`, `POST /api/v1/language/detect`, `GET /api/v1/dashboard/overview`.

## Contributing
- Ensure code passes `ruff` checks and `mypy` type checking.
- Every PR must be independently reviewable and include relevant tests.
- Do not commit `.env` or hardcode secrets in the repository.