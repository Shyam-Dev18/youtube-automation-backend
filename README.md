# YouTube AI Automation Platform

Production-style monorepo for intelligent YouTube publishing workflows. The system combines AI-assisted metadata optimization, secure Google OAuth upload execution, and asynchronous background orchestration.

This repository is designed as a portfolio-grade engineering project demonstrating real-world concerns:

- event-driven processing with Celery
- resilient media upload pipeline with retries and cancellation
- secure auth using Supabase JWT + Google OAuth2
- operational controls for quota-limited external APIs
- modern frontend for moderation, review, and lifecycle management

## Executive Overview

The platform ingests video records, allows human-in-the-loop review, improves metadata via sanitization and optional Gemini rewrite, then uploads to YouTube through background workers.

Core design principles:

- asynchronous and fault-tolerant processing
- deterministic status transitions
- idempotency guards against duplicate uploads
- clean API separation between UI and worker responsibilities
- cloud deployability with independently scalable services

## Architecture

### System Components

- Frontend: React + Vite dashboard for operators
- API Layer: FastAPI for authenticated control-plane endpoints
- Worker Layer: Celery for long-running upload tasks
- Queue/Broker: Redis (local or Upstash)
- Data Layer: Supabase Postgres
- Storage Source: Google Drive
- Destination: YouTube Data API v3
- Optional AI Layer: Gemini metadata rewriting

### Processing Flow

1. Operator creates or reviews a video record.
2. Metadata is edited, sanitized, or AI-rewritten.
3. Upload is triggered from API.
4. Celery worker claims job atomically and marks status uploading.
5. Worker downloads media from Drive to local temp path.
6. Worker uploads to YouTube and persists resulting video id.
7. Worker cleans temp files and updates final state.

### Status Model

- pending_review
- ready_to_upload
- uploading
- uploaded
- failed
- cancelled

## Repository Layout

```
youtube-automation/
├── backend/
│   ├── app/
│   │   ├── api/routes/         # FastAPI routes
│   │   ├── services/           # Google auth, storage, upload, processing
│   │   ├── workers/            # Celery app + worker tasks
│   │   ├── db/                 # Supabase access + schemas
│   │   └── core/               # Configuration + state machine
│   ├── scripts/                # Startup + auth bootstrap
│   ├── tests/                  # Unit and API tests
│   └── README.md               # Backend deep-dive
├── frontend/
│   ├── src/
│   │   ├── pages/              # Dashboard, detail, settings, auth
│   │   ├── hooks/              # Data and upload orchestration hooks
│   │   ├── components/         # Reusable UI building blocks
│   │   └── lib/                # API client, settings, Supabase client
│   └── README.md               # Frontend deep-dive
└── README.md                   # Monorepo guide (this file)
```

## Tech Stack

### Backend

- Python 3.12+
- FastAPI
- Celery
- Redis / Upstash
- Supabase Python client
- Google APIs (Drive + YouTube)
- Gemini API via google-genai
- Pytest

### Frontend

- React 19
- Vite
- Supabase JS client
- Axios
- Tailwind CSS utility styling

## Key Features

- authenticated operator dashboard
- create, list, update, retry, cancel, and delete video records
- metadata validation and sanitization pipeline
- Gemini-powered metadata rewrite with prompt constraints
- asynchronous upload execution with retry backoff
- upload cancellation support and cleanup safety
- protection against editing already uploaded videos
- selective list loading for performance

## Quick Start (Local)

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python scripts/setup_google_auth.py
./scripts/start_all.sh
```

Backend API runs at http://localhost:8000

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Frontend runs at http://localhost:5173

## Deployment Strategy

Deploy as separate services:

- web service: FastAPI
- worker service: Celery
- managed redis: Upstash (or equivalent)
- managed postgres/auth: Supabase
- static frontend: Vercel / Netlify / CDN-backed host

This split mirrors production architectures where API and workers scale independently.

## Google OAuth Secrets and Token in Deployment Environments

The upload pipeline requires OAuth credentials with a refresh token. In production, do not commit these files.

### Recommended Pattern A: File Mount Secrets (best)

If your platform supports secret file mounts:

- mount OAuth client secret JSON to /run/secrets/client_secrets.json
- mount token JSON to /run/secrets/token.json
- set environment variables:

```env
GOOGLE_CREDENTIALS_FILE=/run/secrets/client_secrets.json
GOOGLE_TOKEN_FILE=/run/secrets/token.json
```

Use the same variables in both API and worker services.

### Pattern B: Base64 Environment Variables + Startup Decode

If secret files are not supported, store base64 payloads in env:

- GOOGLE_CREDENTIALS_JSON_B64
- GOOGLE_TOKEN_JSON_B64

At service startup, decode to runtime files before launching app:

```bash
mkdir -p /tmp/google
echo "$GOOGLE_CREDENTIALS_JSON_B64" | base64 -d > /tmp/google/client_secrets.json
echo "$GOOGLE_TOKEN_JSON_B64" | base64 -d > /tmp/google/token.json
export GOOGLE_CREDENTIALS_FILE=/tmp/google/client_secrets.json
export GOOGLE_TOKEN_FILE=/tmp/google/token.json
```

Then start uvicorn or celery process.

Security notes:

- rotate refresh token if exposed
- keep service role keys and OAuth artifacts in secret manager only
- never place token.json in frontend or client-delivered assets

## Quotas and Rate Limits

The platform depends on quota-limited services:

- YouTube Data API daily quota
- Gemini API request/token quota
- Redis command quota (especially on serverless plans)

Operational guidance:

- treat 403/429 as expected operational events
- implement retry discipline only where safe
- monitor queue depth, error rates, and quota dashboards

## Testing and Quality

Backend tests:

```bash
cd backend
source venv/bin/activate
python -m pytest -xvs
```

Frontend production build:

```bash
cd frontend
npm run build
```

## Recruiter-Visible Engineering Highlights

- asynchronous architecture with API/worker decoupling
- authenticated multi-service integration (Supabase + Google OAuth)
- resilient task execution with stateful recovery semantics
- modern React control plane with operational UX concerns
- production-aware handling of third-party API limits

## Documentation Map

- Backend guide: backend/README.md
- Frontend guide: frontend/README.md

## License

Private or custom project license unless specified otherwise.
