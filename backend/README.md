# Backend Service

FastAPI + Celery backend for video metadata processing and YouTube upload orchestration.

This service is designed to run as a standalone backend API that can be consumed by:

- the included frontend dashboard,
- another internal module,
- or any external client with valid auth.

## Responsibilities

- Store and manage video queue records.
- Validate metadata and enforce state transitions.
- Sanitize and optionally rewrite metadata.
- Dispatch uploads asynchronously to Celery workers.
- Expose runtime settings as persisted backend state.
- Provide deterministic error codes and health/readiness signals.

## Service Architecture

### API Layer

- Framework: FastAPI
- Main entry: app/main.py
- Route groups:
  - app/api/routes/videos.py
  - app/api/routes/metadata.py
  - app/api/routes/upload.py
  - app/api/routes/settings.py

### Worker Layer

- Celery app: app/workers/celery_app.py
- Upload task: app/workers/upload_worker.py

Execution pipeline:

1. API validates trigger conditions.
2. Task is queued to Redis broker.
3. Worker atomically claims the video row.
4. Worker downloads Drive file and uploads to YouTube.
5. Row status is updated to uploaded or failed.

### Data and Integrations

- DB: Supabase/PostgreSQL
- Broker: Redis
- Google APIs: Drive + YouTube
- Optional AI provider: Gemini

## Video States

Allowed status values:

- pending_review
- ready_to_upload
- uploading
- uploaded
- failed
- cancelled

State transitions are enforced centrally to prevent invalid operations.

## API Behavior and Contract

All API routes return a normalized envelope.

Success shape:

```json
{
  "success": true,
  "message": "...",
  "data": {},
  "meta": {}
}
```

Error shape:

```json
{
  "success": false,
  "error": {
    "code": "resource_not_found",
    "message": "...",
    "details": {},
    "request_id": "..."
  }
}
```

Common error codes include:

- auth_required
- forbidden
- validation_failed
- resource_not_found
- invalid_state_transition
- dependency_unavailable
- request_failed

## Authentication

Supported auth modes:

1. Bearer token (Supabase JWT)
2. API key via X-API-Key header when BACKEND_API_KEY is configured

Use API key mode for backend-only integrations and service-to-service access.

## Setup (Local)

### Prerequisites

- Python 3.11+ (3.12 recommended)
- Redis instance
- Supabase project with schema
- Google OAuth credentials and token

### Install

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Required Environment Variables

At minimum configure:

- SUPABASE_URL
- SUPABASE_KEY
- REDIS_URL
- GOOGLE_CREDENTIALS_FILE
- GOOGLE_TOKEN_FILE

Recommended:

- BACKEND_API_KEY
- GEMINI_API_KEY
- SETTINGS_STORE_PATH
- DEFAULT\_\* runtime defaults

### Initialize Google OAuth Token

```bash
python scripts/setup_google_auth.py
```

### Run API + Worker Together

```bash
./scripts/start_all.sh
```

This starts:

- Celery worker (background)
- FastAPI server on port 8000

### Run Individually (Useful in Production)

API:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Worker:

```bash
celery -A app.workers.celery_app worker --loglevel=info
```

## Frontend and Non-Frontend Usage

### With Frontend

Frontend calls this backend directly and uses:

- /api/videos
- /api/metadata
- /api/upload
- /api/settings

### Without Frontend

Any client can use the same routes.

Minimal flow:

1. POST /api/videos
2. POST /api/upload/{video_id}
3. GET /api/videos/{video_id}

Optional operations:

- sanitize/rewrite metadata before upload
- retry failed uploads
- update backend runtime settings

## Runtime Settings API

Settings are persisted server-side and shared across clients.

- GET /api/settings
- PUT /api/settings

This is the source of truth for:

- auto upload enablement
- auto upload interval
- privacy default
- extra tags/description defaults
- API rate limits

## Rate Limiting

Rate limits are enforced by backend dependencies and can be configured via settings.

Current limit keys include:

- rate_limit_upload_per_minute
- rate_limit_metadata_per_minute
- rate_limit_general_per_minute

## Health and Readiness

- GET /health: liveness only
- GET /ready: dependency readiness summary (Redis, Supabase)

A 503 on /ready indicates degraded dependencies and should block production traffic routing.

## Testing

```bash
source venv/bin/activate
pytest -q
```

Test suite covers:

- route contracts
- validation paths
- settings persistence
- upload-route edge cases
- metadata service behaviors

## Docker and Deployment

### Why Docker is Recommended

- consistent runtime for API and worker
- simple scaling model
- reproducible production builds

### Local Docker Compose

```bash
cp .env.local.example .env
docker compose -f docker-compose.local.yml up --build
```

### Production Docker Compose

```bash
cp .env.production.example .env
docker compose -f docker-compose.prod.yml up -d
```

Production notes:

- Set BACKEND_IMAGE to your pushed registry image.
- Use managed Redis via REDIS_URL (production compose does not run local redis).
- Keep GOOGLE_TOKEN_FILE on persistent volume so refresh token updates survive restarts.

### Production Pattern

Deploy as two services using same image or two images:

- API process
- Worker process

Both share:

- environment variables
- secrets
- network access to Redis and Supabase

## Operational Recommendations

- Monitor worker logs and retry/failure rates.
- Alert on /ready != 200 for sustained windows.
- Track queue depth and task lag.
- Rotate secrets on a schedule.
- Do not store OAuth artifacts in git.

## Troubleshooting Quick Guide

1. Upload stuck in pending_review:

- check worker is running
- check Redis connectivity
- inspect worker log for claim/transition errors

2. rewrite endpoint returns dependency_unavailable:

- verify GEMINI_API_KEY and quota/billing

3. ready endpoint returns degraded:

- inspect Redis URL/TLS settings and Supabase credentials

4. auth failures:

- verify bearer token validity or BACKEND_API_KEY match
