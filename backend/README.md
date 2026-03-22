# Backend Service Documentation

Asynchronous task execution layer for video upload orchestration, built on FastAPI and Celery.

## Purpose

This service provides two primary functions:

1. **Control Plane** (FastAPI): Authenticated REST API for video lifecycle control, metadata enhancement, and job dispatch.
2. **Execution Plane** (Celery): Distributed worker pool claiming and executing long-running upload tasks with failure recovery.

## Architecture

### FastAPI Application (`app/main.py`)

All routes require valid Supabase JWT in `Authorization` header.

**Route Groups**:

- `/api/videos`: CRUD operations for video records
- `/api/metadata`: Sanitize and rewrite operations
- `/api/upload`: Queue, cancel, and retry job control

**Patterns**:

- Dependency injection via `Depends()` for auth and database access
- Structured error responses with HTTP status codes matching semantics
- Request/response validation via Pydantic models

### Celery Worker (`app/workers/upload_worker.py`)

Single task type: `process_upload_worker_task(video_id, drive_file_id, metadata)`.

**Execution Flow**:

1. Claim task via atomic state transition (status: pending → uploading).
2. Short-circuit if already cancelled or non-uploadable.
3. Download media from Google Drive to `/tmp/{video_id}.mp4`.
4. Upload to YouTube with metadata.
5. Persist youtube_video_id and final state.
6. Cleanup temp file in finally block.

**Failure Handling**:

- Transient errors: Exponential backoff retry (5s, 20s, 80s).
- Permanent errors (4xx, invalid file format): Immediate fail without retry.
- Max retries: 3, then marked failed.

### Database Layer (`app/db/`)

Supabase PostgreSQL schema with row-level security policies.

**Key Tables**:

- `videos`: Core record with status, metadata, audit fields.
- Relationships: One record per video, supports concurrent uploads.

**State Transitions**:

```
pending_review → ready_to_upload → uploading → uploaded
                                 ↓
                              failed ↔ ready_to_upload (retry)
                                 ↓
                            cancelled (user-initiated)
```

### External Integrations

- **Google Auth** (`app/services/google_auth.py`): OAuth2 credential loading and refresh.
- **Google Drive** (`app/services/storage/drive_service.py`): Streaming download to local temp.
- **Google YouTube** (`app/services/upload/youtube_service.py`): Video upload with metadata.
- **Gemini** (`app/services/processing/rewriter.py`): Metadata rewrite via gen AI (optional).

## Setup & Deployment

### Local Development

```bash
# Create environment
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with Supabase, Redis, Gemini API key

# Bootstrap Google OAuth (one-time, interactive)
python scripts/setup_google_auth.py

# Run
./scripts/start_all.sh
```

**Services Start**:
- Celery worker: Listens on Redis broker
- FastAPI: HTTP on port 8000

### Docker Deployment

```bash
docker-compose up --build
```

Includes local Redis instance for broker testing.

### Cloud Deployment

#### Prerequisites

- Supabase project (PostgreSQL database, auth service)
- Upstash Redis instance (rediss:// URL with TLS)
- Google OAuth credentials (client_secrets.json)
- Google OAuth token (token.json, obtained via setup script)

#### Service Replication

Create two workloads in your platform (Koyeb, Railway, Render, etc.):

**API Service**:
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Worker Service**:
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
CMD ["celery", "-A", "app.workers.celery_app", "worker", "--loglevel=info"]
```

Both services consume the same environment variables.

#### Secrets Management

**Google OAuth Credentials**:

Create a secret in your platform containing the OAuth client JSON file. Mount or inject as `/run/secrets/client_secrets.json`.

Create another secret for the token JSON file. Mount or inject as `/run/secrets/token.json`.

Set environment variables:
```env
GOOGLE_CREDENTIALS_FILE=/run/secrets/client_secrets.json
GOOGLE_TOKEN_FILE=/run/secrets/token.json
```

**Alternative**: Encode files as base64 and decode at startup (see root README).

## Configuration

### Environment Variables

| Variable | Required | Example |
|----------|----------|---------|
| SUPABASE_URL | Yes | https://xyz.supabase.co |
| SUPABASE_KEY | Yes | eyJ0eX... (service-role key) |
| REDIS_URL | Yes | rediss://user:pass@host:port |
| GOOGLE_CREDENTIALS_FILE | Yes | /run/secrets/client_secrets.json |
| GOOGLE_TOKEN_FILE | Yes | /run/secrets/token.json |
| GEMINI_API_KEY | No | ai-... (if using metadata rewrite) |
| DEFAULT_CHANNEL_HANDLE | No | @MyChannel |
| ALLOWED_DOMAINS | No | yoursite.com,support.com |

### Celery Tuning

Configured in `app/workers/celery_app.py`:

- `task_ignore_result=True`: Disables Redis result backend writes (50% command reduction).
- `broker_heartbeat=60`: Heartbeat every 60 seconds (vs default 2s).
- `worker_prefetch_multiplier=1`: Consume one task at a time.
- `task_acks_late=True`: Acknowledge after execution (fault-tolerant).

## Testing

### Unit Tests

```bash
python -m pytest tests/ -xvs
```

**Test Coverage**:
- Metadata sanitization (URL/watermark removal, deduplication)
- Gemini rewrite integration (mocked)
- Upload idempotency (atomic state transitions)
- Worker failure recovery (retry, permanent errors)
- Video CRUD operations and validation

### Integration Tests

Run full stack locally:

```bash
./scripts/start_all.sh &
# Wait for both services to be ready
python tests/seed/insert_video.py
# Monitor celery.log in logs/
```

## Troubleshooting

### Service Won't Start

**FastAPI**:
- Check port 8000 is free: `lsof -i :8000`
- Verify venv activated: `which python`

**Celery**:
- Check Redis connectivity: `redis-cli -u $REDIS_URL ping`
- Check app imports: `python -c 'from app.workers.celery_app import celery_app'`

### Videos Not Downloading

Check worker logs: `tail -f logs/celery.log`

Expected messages:
- `Starting Drive download` indicates claim succeeded.
- `Skipping: Video is not in an uploadable state` indicates status guard triggered (expected if record changed).

### Authentication Failures

Verify Google OAuth setup:
```bash
python scripts/setup_google_auth.py
```

Check token is not expired:
```python
from app.services.google_auth import get_google_credentials
creds = get_google_credentials()
print(f"Valid: {creds.valid}, Expired: {creds.expired}")
```

### Redis Connection Errors

If using Upstash:
- Ensure URL is `rediss://` (not `redis://`).
- Ensure `?ssl_cert_reqs=CERT_NONE` suffix if needed (check Upstash console).
- Test locally: `redis-cli -u "$REDIS_URL" ping`

## Performance Monitoring

### Metrics to Track

- Queue depth: Number of pending tasks.
- Worker utilization: Active tasks / worker count.
- Error rate: Failed tasks / total tasks.
- Upload duration: YouTube API latency.
- Redis command latency: Broker throughput.

### Optimization Levers

- **Increase workers**: Horizontal scaling for queue throughput.
- **Increase concurrency**: `celery worker -c 4` for CPU-bound rewrite tasks.
- **Adjust heartbeat**: Lower for real-time responsiveness, raise for minimal overhead.
- **Monitor Upstash quota**: Set alerts on command usage.

## Security Considerations

- Service role key (`SUPABASE_KEY`) never exposed in frontend or client distribution.
- Google tokens stored with restricted file permissions, never in logs.
- Temporary video files stored in `/tmp` with restrictive umask.
- All external API calls use client libraries with built-in TLS verification.

## Deployment Checklist

- [ ] Reserve Supabase project and initialize schema
- [ ] Provision Upstash Redis instance
- [ ] Create Google OAuth app and download credentials
- [ ] Run `setup_google_auth.py` to generate token
- [ ] Create API service container and deploy
- [ ] Create worker service container and deploy
- [ ] Monitor logs for connection errors
- [ ] Test upload flow end-to-end
- [ ] Set up alerting for error rates and queue depth
