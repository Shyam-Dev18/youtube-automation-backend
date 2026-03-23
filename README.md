# YouTube Automation Platform

Production-oriented video publishing automation with a standalone backend API, asynchronous upload workers, and an optional React control panel.

## What This Project Solves

This system manages the full lifecycle of long-form or short-form video publishing:

1. Store a video task with Google Drive file reference.
2. Validate and edit metadata.
3. Sanitize and optionally rewrite metadata with AI.
4. Dispatch upload jobs asynchronously.
5. Track upload state transitions and failure reasons.
6. Retry or cancel safely with clear API behavior.

The backend is usable in two modes:

- With frontend: operator UI for queue management and status monitoring.
- Without frontend: any external module or service can call the backend API directly.

## Repository Structure

- backend: FastAPI API, Celery worker, settings store, tests, deployment assets.
- frontend: React + Vite operator UI.
- LICENSE: project license.

## Core Architecture

- API: FastAPI application exposing versioned endpoints under /api.
- Queue execution: Celery worker processing upload tasks.
- Broker: Redis (recommended managed Redis in production).
- Persistent data: Supabase PostgreSQL.
- External providers: Google Drive download + YouTube upload.
- Optional AI: Gemini metadata rewrite.

### Reliability Design Highlights

- State machine guarded transitions for upload lifecycle.
- Idempotent upload trigger behavior.
- Structured error envelope with machine-readable codes.
- Request correlation IDs on responses.
- Retry strategy for transient worker failures.
- Permanent-error classification to avoid useless retries.
- Persisted backend runtime settings via settings API.

## Runtime Modes

### Mode A: Full Stack (Frontend + Backend)

Use this when you want a web dashboard for manual operations.

- Start backend API + worker.
- Start frontend app.
- Authenticate either by Supabase session or backend API key mode.

### Mode B: Backend-Only (No Frontend)

Use this when another service or module owns UI/automation.

- Start backend API + worker only.
- Use API key or bearer auth.
- Call endpoints directly from your own system.

The backend contract is identical in both modes.

## Quick Start (Local)

### Prerequisites

- Python 3.11+ (3.12 recommended)
- Node.js 18+
- Redis reachable from backend
- Supabase project and schema
- Google OAuth credentials for Drive/YouTube

### 1) Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Then configure backend .env with:

- SUPABASE_URL
- SUPABASE_KEY
- REDIS_URL
- GOOGLE_CREDENTIALS_FILE and GOOGLE_TOKEN_FILE (or base64 env alternatives)
- BACKEND_API_KEY (recommended for service-to-service and standalone mode)

Run:

```bash
python scripts/setup_google_auth.py
./scripts/start_all.sh
```

Backend endpoints:

- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/ready

Docker-based backend runs:

```bash
cd backend
cp .env.local.example .env
docker compose -f docker-compose.local.yml up --build
```

Production-style backend docker run:

```bash
cd backend
cp .env.production.example .env
docker compose -f docker-compose.prod.yml up -d
```

### 2) Frontend (Optional)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Frontend default URL:

- http://127.0.0.1:5173

## API Contract Summary

### Response Envelope

Success response:

```json
{
  "success": true,
  "message": "...",
  "data": {},
  "meta": {}
}
```

Error response:

```json
{
  "success": false,
  "error": {
    "code": "validation_failed",
    "message": "...",
    "details": {},
    "request_id": "..."
  }
}
```

### Primary Endpoint Groups

- /api/videos
  - create, list, get, update, delete
- /api/metadata
  - sanitize, rewrite
- /api/upload
  - trigger, cancel, retry
- /api/settings
  - get and update persisted runtime settings

## Typical Backend-Only Flow

1. PUT /api/settings to define runtime defaults.
2. POST /api/videos to create a queue item.
3. Optionally call sanitize/rewrite and PATCH metadata.
4. POST /api/upload/{id} to enqueue upload.
5. Poll GET /api/videos/{id} until uploaded, failed, or cancelled.
6. Use retry/cancel endpoints when needed.

## Deployment Recommendation

Use containers for production.

Why containerize:

- Same runtime across local, staging, production.
- Easier rollbacks and reproducible builds.
- Cleaner separation of API and worker processes.

Suggested deployment topology:

- Service 1: backend API container
- Service 2: Celery worker container
- Managed Redis
- Supabase managed Postgres
- Static frontend deployment (optional)

See backend deployment details in backend/README.md.

## Security Notes

- Never commit real secrets or tokens.
- Rotate BACKEND_API_KEY before production go-live.
- Keep Supabase service role keys backend-only.
- Restrict CORS to known frontend origins.
- Restrict OAuth credentials and token file access.

## Testing

Backend:

```bash
cd backend
source venv/bin/activate
pytest -q
```

Frontend:

```bash
cd frontend
npm run lint
npm run build
```

## Production Readiness Checklist

- [ ] health and ready endpoints verified in deployed environment
- [ ] Redis connectivity stable under load
- [ ] Celery worker logs and restart policy configured
- [ ] Supabase credentials scoped correctly
- [ ] BACKEND_API_KEY configured and validated
- [ ] Google OAuth credentials and token mounted as secrets
- [ ] frontend points to deployed backend URL
- [ ] error monitoring/log aggregation enabled
- [ ] end-to-end upload smoke test run on deployment

## License

See LICENSE.
