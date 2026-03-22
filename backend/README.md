# Backend Service Guide

FastAPI and Celery backend powering a production-style YouTube automation pipeline.

## What This Service Does

- exposes authenticated REST APIs for video lifecycle control
- validates and sanitizes metadata before publishing
- optionally rewrites metadata with Gemini
- dispatches long-running uploads to Celery workers
- downloads source media from Google Drive
- uploads to YouTube with failure handling and retry semantics

## Technical Stack

- FastAPI for API contracts and dependency injection
- Celery for asynchronous distributed task execution
- Redis for task broker transport
- Supabase Postgres for durable state
- Google OAuth2 credentials for Drive and YouTube APIs
- Gemini API for metadata generation
- Pytest for backend verification

## High-Level Architecture

Control plane and execution plane are separated:

- API service validates state and enqueues work.
- Worker service claims work atomically and executes upload pipeline.
- Database remains source of truth for status and audit fields.

This architecture supports horizontal scaling and resilience under transient failures.

## Environment Variables

Copy .env.example to .env and populate values.

Required variables:

```env
SUPABASE_URL=
SUPABASE_KEY=
REDIS_URL=
GOOGLE_CREDENTIALS_FILE=client_secrets.json
GOOGLE_TOKEN_FILE=token.json
GEMINI_API_KEY=
DEFAULT_CHANNEL_HANDLE=
ALLOWED_DOMAINS=
```

Notes:

- SUPABASE_KEY must be service-role on backend.
- REDIS_URL can be redis:// for local or rediss:// for hosted TLS.
- ALLOWED_DOMAINS is comma-separated and used as prompt guardrail.

## Google OAuth Setup

### Local Development

1. Place OAuth client JSON in backend directory as client_secrets.json.
2. Run one-time auth bootstrap.

```bash
python scripts/setup_google_auth.py
```

3. This generates token.json with refresh token.

The worker refreshes tokens automatically when expired.

### Deployment Secrets Strategy

Do not commit OAuth artifacts.

Preferred approach:

- mount secret files
- set GOOGLE_CREDENTIALS_FILE and GOOGLE_TOKEN_FILE absolute paths

Alternative when file mounts are unavailable:

```bash
mkdir -p /tmp/google
echo "$GOOGLE_CREDENTIALS_JSON_B64" | base64 -d > /tmp/google/client_secrets.json
echo "$GOOGLE_TOKEN_JSON_B64" | base64 -d > /tmp/google/token.json
export GOOGLE_CREDENTIALS_FILE=/tmp/google/client_secrets.json
export GOOGLE_TOKEN_FILE=/tmp/google/token.json
```

Use this bootstrap block in both web and worker startup commands.

## Local Run

### Option A: Unified Script

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python scripts/setup_google_auth.py
./scripts/start_all.sh
```

This starts:

- Celery worker (background)
- FastAPI server on port 8000

### Option B: Separate Processes

Terminal 1:

```bash
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Terminal 2:

```bash
source venv/bin/activate
celery -A app.workers.celery_app worker --loglevel=info
```

## Docker and Compose

```bash
docker-compose up --build
```

Use for local reproducibility and dependency parity.

## Deployment Topology

Deploy as two services:

- backend-api: FastAPI HTTP service
- backend-worker: Celery worker service

Both services must share:

- same REDIS_URL
- same Supabase credentials
- same Google token secret source

## API Summary

Primary route groups:

- /api/videos for listing, creating, updating, deleting records
- /api/metadata for sanitize and rewrite actions
- /api/upload for trigger, cancel, retry upload jobs

Behavioral controls implemented:

- cannot edit uploaded videos
- cannot delete uploading/uploaded videos
- idempotency guard for duplicate upload dispatch

## Worker Behavior

Upload worker flow:

1. claim record using atomic status transition condition
2. short-circuit if already cancelled or non-uploadable
3. download media from Google Drive to temp file
4. upload to YouTube with provided metadata
5. persist uploaded state and youtube_video_id
6. cleanup local temp file in finally block

Retry behavior:

- exponential backoff for transient failures
- permanent errors are marked failed directly

## Reliability and Performance Notes

- Celery configured to reduce Redis chatter by disabling task result backend writes.
- worker prefetch set to 1 for predictable task consumption.
- heartbeat interval tuned to reduce idle command volume.

## Testing

Run backend suite:

```bash
source venv/bin/activate
python -m pytest -xvs
```

Current test coverage validates:

- metadata sanitize/rewrite endpoints
- upload trigger idempotency and cancellation
- worker failure paths and cleanup
- video listing and update behaviors

## Troubleshooting

### Video not downloading to temp

Check worker log for skipped claim message. If status is already uploading/uploaded/cancelled, worker intentionally exits before download.

### Gemini errors

- 404 model not found: verify model name and API version support.
- 429 quota exhausted: upgrade plan or throttle rewrite usage.

### YouTube upload quota exhausted

Daily quota is managed by Google. Wait for reset or request increased quota.

### Redis command spikes

Ensure worker is not left running idle unnecessarily and verify tuned Celery settings are active.

## Security and Compliance

- never expose SUPABASE service role key in frontend
- protect OAuth token and refresh token as high-sensitivity secrets
- enforce HTTPS and secure secret storage in production
- redact logs that may contain external API payloads
