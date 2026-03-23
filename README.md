# YouTube AI Automation Platform

High-performance video publishing orchestration system combining AI-assisted metadata optimization with resilient asynchronous upload execution.

## Overview

This platform implements a production-grade video lifecycle management service designed to reduce manual publishing overhead through intelligent metadata enhancement and automated quality assurance workflows. The system is architected for horizontal scalability, fault tolerance, and cost-efficient resource utilization across distributed components.

The core value proposition: reduce time-to-publish and enforce metadata quality standards through human-in-the-loop review workflows combined with deterministic background job execution.

## System Architecture

### Component Topology

```
┌─────────────────────────────────────────────────────────────┐
│                    Operator Control Plane                     │
│  React SPA (Vercel) → FastAPI REST Gateway (Koyeb/Railway)  │
└────────────┬────────────────────────────────────┬────────────┘
             │                                    │
         JWT + Supabase                 Service-Role Auth
             │                                    │
      ┌──────▼──────────┐         ┌──────────────▼─────────┐
      │  Supabase Auth  │         │   Execution Cluster    │
      │  + PostgreSQL   │         │   - Celery Workers     │
      │                │         │   - Job State Machine  │
      └─────────────────┘         │   - Drive/YouTube I/O  │
                                  └──────────┬─────────────┘
                                             │
                                    ┌────────▼────────┐
                                    │  Upstash Redis  │
                                    │  (Task Broker)  │
                                    └─────────────────┘
```

### Processing Pipeline

1. **Ingestion**: Operator creates video record with drive file reference and initial metadata.
2. **Review**: Human evaluates and edits metadata (title, description, tags).
3. **Enhancement**: Apply sanitization (URL stripping, watermark removal) or Gemini-powered rewrite.
4. **Publication**: Dispatch asynchronous upload task to worker pool.
5. **Execution**: Worker claims task atomically, downloads from Drive, uploads to YouTube.
6. **Completion**: Record persists YouTube video ID and terminal state.

### Reliability Guarantees

- **At-least-once semantics**: Tasks survive transient failures via exponential backoff retry.
- **Idempotency guards**: Duplicate upload prevention via atomic state transitions.
- **Graceful cancellation**: In-flight uploads can be cancelled with immediate cleanup.
- **Deterministic state machine**: Six-state model prevents invalid transitions.

## Technology Stack

| Concern          | Chosen                          | Rationale                                                                    |
| ---------------- | ------------------------------- | ---------------------------------------------------------------------------- |
| API Framework    | FastAPI                         | Type-safe async I/O, automatic OpenAPI schema, built-in dependency injection |
| Task Queue       | Celery                          | Distributed task execution, configurable retry policies, result tracking     |
| Message Broker   | Redis                           | Atomic operations for claim guards, efficient pub/sub for signaling          |
| Data Store       | Supabase (PostgreSQL)           | ACID compliance, row-level security, managed auth service                    |
| Authentication   | Supabase JWT                    | Zero-trust token-based, works across web + API boundaries                    |
| Frontend         | React + Vite                    | Component composition, fast build/reload, tree-shakeable dependency tree     |
| Content Delivery | Vercel                          | Static asset caching, edge execution, automatic HTTPS                        |
| External APIs    | Google (Drive, YouTube), Gemini | Industry standard, well-documented, mature client libraries                  |

## Feature Set

### Core Capabilities

- **Video Lifecycle Management**: Create, read, update (non-uploaded), delete operations with role-based access.
- **Metadata Quality Gates**: Validation layer enforces title/description length and format constraints.
- **Sanitization Pipeline**: Automated removal of promotional language, URLs, and watermarks.
- **AI-Powered Rewriting**: Gemini integration for context-aware metadata generation with domain constraints.
- **Asynchronous Publishing**: Background worker claims jobs atomically; no duplicate executions.
- **Transient Fault Recovery**: Exponential backoff with max retry limits; permanent errors fast-fail.
- **Cancellation Support**: Mark in-flight uploads as cancelled; worker exits gracefully during next cycle.
- **Operator Observability**: Real-time status, error traces, audit trail of all state changes.

### Advanced Engineering

- **Result Backend Disabled**: Celery writes task state only to message broker, not persistent storage; reduces Redis load by ~50%.
- **Pre-fetch Tuning**: Workers consume one task at a time, reducing idle polling overhead.
- **Heartbeat Optimization**: Broker heartbeats reduced from 2s to 60s default; configurable for low-latency scenarios.
- **Atomic Claim Logic**: Single database update guards against race conditions; multiple workers safely share queue.
- **Temp File Lifecycle**: Download completions guarantee cleanup in finally block, even on exception paths.

## Getting Started

### Local Development Setup

**Prerequisites**: Python 3.12+, Node.js 18+, Docker (optional).

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with Supabase, Redis, Gemini, and Google OAuth details

# Bootstrap Google OAuth workflow (opens browser for auth)
python scripts/setup_google_auth.py

# Start API server and Celery worker
./scripts/start_all.sh
# Backend available at http://localhost:8000
```

#### Frontend

In a separate terminal:

```bash
cd frontend
npm install
cp .env.example .env
# Update VITE_API_URL, VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY

npm run dev
# Frontend available at http://localhost:5173
```

### Deployment Architecture

Deploy as two horizontally-scalable services:

#### Service 1: API Gateway

- **Container**: FastAPI application
- **Command**: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
- **Environment**: [See configuration section](#configuration)
- **Replicas**: Scale based on request rate (CPU/memory light)
- **Example Hosts**: Koyeb, Railway, Render

#### Service 2: Worker Pool

- **Container**: Celery worker
- **Command**: `celery -A app.workers.celery_app worker --loglevel=info`
- **Environment**: Same as API service
- **Replicas**: Scale based on queue depth
- **Example Hosts**: Koyeb, Railway, Render (or dedicated VMs)

Both services consume the same external dependencies:

- Redis (Upstash recommended)
- Supabase PostgreSQL
- Google OAuth credentials and token

## Configuration

### Environment Variables

Backend and workers share config via `.env`:

```env
# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key

# Redis / Message Broker
REDIS_URL=rediss://your-user:your-pass@your-host:port

# Google Integration
GOOGLE_CREDENTIALS_FILE=/run/secrets/client_secrets.json
GOOGLE_TOKEN_FILE=/run/secrets/token.json

# Optional AI Enhancement
GEMINI_API_KEY=your-gemini-key

# Optional backend-to-backend auth
BACKEND_API_KEY=replace-with-strong-random-secret

# Backend settings persistence
SETTINGS_STORE_PATH=data/settings.json

# Metadata Constraints
DEFAULT_CHANNEL_HANDLE=@YourChannel
ALLOWED_DOMAINS=yoursite.com,support.com

# Optional upload metadata defaults (v1 placeholders)
DEFAULT_VIDEO_PRIVACY=private
DEFAULT_VIDEO_CATEGORY_ID=22
DEFAULT_VIDEO_LANGUAGE=
DEFAULT_VIDEO_LOCATION=
DEFAULT_PLAYLIST_ID=
DEFAULT_CAPTIONS_ENABLED=false
DEFAULT_MADE_FOR_KIDS=false

# Optional backend settings defaults
DEFAULT_AUTO_UPLOAD_ENABLED=false
DEFAULT_AUTO_UPLOAD_INTERVAL_SECONDS=300
DEFAULT_EXTRA_TAGS=
DEFAULT_EXTRA_DESCRIPTION=
```

### Google OAuth Secrets in Production

**Do not commit OAuth artifacts to version control.**

#### Option 1: Secret File Mount (Recommended)

Store credential files in your platform's secret management:

```bash
# On service startup, mount files as read-only:
GOOGLE_CREDENTIALS_FILE=/run/secrets/client_secrets.json
GOOGLE_TOKEN_FILE=/run/secrets/token.json
```

Supported platforms: Docker Swarm, Kubernetes, Nomad, etc.

#### Option 2: Base64 Inline Environment Variables

For platforms without file mount support:

1. Encode credentials as base64:

   ```bash
   cat client_secrets.json | base64 -w0 > /tmp/creds.b64
   cat token.json | base64 -w0 > /tmp/token.b64
   ```

2. Store as environment secrets:

   ```env
   GOOGLE_CREDENTIALS_JSON_B64=<base64 string>
   GOOGLE_TOKEN_JSON_B64=<base64 string>
   ```

3. Backend auto-decodes on startup (see `app/core/config.py`).

## API Endpoints

### Video Management

| Method | Path               | Purpose                                       |
| ------ | ------------------ | --------------------------------------------- |
| GET    | `/api/videos`      | List videos with optional status filter       |
| GET    | `/api/videos/{id}` | Fetch one video by ID                         |
| POST   | `/api/videos`      | Create new video record                       |
| PATCH  | `/api/videos/{id}` | Update metadata (blocked for uploaded videos) |
| DELETE | `/api/videos/{id}` | Delete video (blocked for uploading/uploaded) |

### Runtime Settings API

| Method | Path            | Purpose                                             |
| ------ | --------------- | --------------------------------------------------- |
| GET    | `/api/settings` | Fetch backend-persisted runtime settings            |
| PUT    | `/api/settings` | Update runtime settings for backend-only automation |

### Publication Control

| Method | Path                      | Purpose                            |
| ------ | ------------------------- | ---------------------------------- |
| POST   | `/api/upload/{id}`        | Queue upload task to worker        |
| POST   | `/api/upload/{id}/cancel` | Mark in-flight upload as cancelled |
| POST   | `/api/upload/{id}/retry`  | Reset failed upload to ready state |

Upload trigger behavior is idempotent:

- If already uploaded, API returns 200 with `idempotent=true` and does not enqueue a task.
- If currently uploading, API returns 200 with `idempotent=true` and does not enqueue a duplicate task.

### Metadata Enhancement

| Method | Path                     | Purpose                                   |
| ------ | ------------------------ | ----------------------------------------- |
| POST   | `/api/metadata/sanitize` | Remove URLs, promotional text, watermarks |
| POST   | `/api/metadata/rewrite`  | Generate metadata using Gemini            |

Auth modes:

- Supabase JWT: `Authorization: Bearer <token>`
- Service API key (optional): `X-API-Key: <BACKEND_API_KEY>`

If `BACKEND_API_KEY` is configured, invalid keys return 403.

Health endpoints:

- `GET /health` (liveness)
- `GET /ready` (readiness/config visibility)

## Backend-Only Integration Flow

1. Configure service defaults:
   - `PUT /api/settings` with `auto_upload_enabled`, `video_privacy`, etc.
2. Create a video task:
   - `POST /api/videos`
3. Optional metadata operations:
   - `POST /api/metadata/sanitize`
   - `POST /api/metadata/rewrite`
   - `PATCH /api/videos/{id}`
4. Trigger upload:
   - `POST /api/upload/{id}`
5. Poll status:
   - `GET /api/videos/{id}` until terminal state (`uploaded`, `failed`, `cancelled`)
6. Retry if needed:
   - `POST /api/upload/{id}/retry` then trigger again

Retry behavior:

- Worker retries transient failures with bounded exponential backoff.
- Permanent errors (invalid payload/auth/file) are marked `failed` without infinite retries.

## Testing & Quality

### Backend Test Suite

```bash
cd backend
source venv/bin/activate
python -m pytest -xvs
```

**Coverage**: 31 tests validating metadata processing, upload idempotency, worker failure recovery, and API contracts.

### Frontend Production Build

```bash
cd frontend
npm run build
npm run preview
```

## Performance Characteristics

### Baseline Metrics (Single Worker, Local Redis)

| Operation          | Latency P50 | Latency P95 | Notes                       |
| ------------------ | ----------- | ----------- | --------------------------- |
| Video list         | 45ms        | 120ms       | Depends on Supabase network |
| Metadata sanitize  | 80ms        | 250ms       | Regex-heavy, CPU-bound      |
| Gemini rewrite     | 2-4s        | 8s          | External API latency        |
| Upload queue claim | 15ms        | 40ms        | Atomic DB transition        |

### Scaling Behavior

- **Horizontal**: Add worker replicas to consume queue independently.
- **Vertical**: Increase worker process count with `--concurrency` flag.
- **Bottleneck**: Redis command throughput (mitigated by result backend disabling).

## Security & Compliance

### Data Protection

- Backend service role credentials never exposed in frontend.
- JWT tokens validated server-side on every request.
- Google OAuth tokens stored securely; refreshed transparently.
- Temporary files deleted in finally blocks; no residual data on worker nodes.

### API Security

- CORS enforced; frontend domain whitelisted.
- HTTPS enforced in production.
- Rate limiting recommended at CDN/reverse proxy layer.

### Audit Trail

All state transitions logged with timestamps and operator context (via JWT).

## Known Limitations & Roadmap

### Current Constraints

- YouTube daily upload quota applies per channel/API key.
- Gemini free tier has request/token limits; upgrade for production scale.
- Redis command quota on serverless plans; monitor usage.

### Future Enhancements

- Batch upload mode for bulk ingestion.
- Custom metadata templates per channel.
- Integration with other platforms (TikTok, Instagram Reels).
- Advanced scheduling (embargo dates, time-of-day targeting).

## Contributing

- Fork repository, branch from `main`.
- Ensure tests pass: `cd backend && python -m pytest -xvs`.
- Ensure frontend builds: `cd frontend && npm run build`.
- Submit PR with description of changes.

## License

Proprietary. All rights reserved.

---

### Quick Reference

- **Repository**: [GitHub link if public]
- **Backend Docs**: [backend/README.md](backend/README.md)
- **Frontend Docs**: [frontend/README.md](frontend/README.md)
- **Architecture Decision Records**: [docs/adr/](docs/adr/) (if available)
- **Deployment Runbooks**: [ops/runbooks/](ops/runbooks/) (if available)
