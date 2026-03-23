# Backend Service

Standalone FastAPI backend for metadata processing and YouTube upload automation.

Long-running upload work (Drive download and YouTube upload) runs in-process with asyncio + BackgroundTasks.

## Features

- Video lifecycle state management
- Metadata sanitize and rewrite endpoints
- Upload trigger, cancel, and retry endpoints
- Structured response envelopes and request IDs
- Settings persistence via API

## Prerequisites

- Python 3.11+ (3.12 recommended)
- Supabase project with schema applied
- Google OAuth credentials for Drive/YouTube

## Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure .env minimum values:

- SUPABASE_URL
- SUPABASE_KEY
- GOOGLE_CREDENTIALS_FILE
- GOOGLE_TOKEN_FILE

Recommended values:

- BACKEND_API_KEY
- GEMINI_API_KEY
- CORS_ORIGINS

Create Google token:

```bash
python scripts/setup_google_auth.py
```

## Run

```bash
./scripts/start_all.sh
```

Or run directly:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Verify

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
```

Open API docs:

- http://127.0.0.1:8000/docs

## Run Tests

```bash
source venv/bin/activate
pytest -q
```

## Endpoints

- /api/videos
- /api/metadata
- /api/upload
- /api/settings

## Envelope Contract

- Success: success, message, data, meta
- Error: success=false, error.code, error.message, error.details, error.request_id

## Deploy Backend on Render

This project includes Docker and Render blueprint files:

- Dockerfile
- .dockerignore
- scripts/docker-entrypoint.sh
- render.yaml

### Option A: Blueprint Deploy (Recommended)

1. Push repo to GitHub.
2. In Render: New + -> Blueprint.
3. Select your repo and branch.
4. Render will detect backend/render.yaml and create one web service.
5. Fill required secret env vars in Render dashboard:
   - SUPABASE_URL
   - SUPABASE_KEY
   - BACKEND_API_KEY
   - CORS_ORIGINS
   - GOOGLE_CREDENTIALS_JSON (raw JSON of client_secrets.json)
   - GOOGLE_TOKEN_JSON (raw JSON of token.json)
6. Deploy.

### Option B: Manual Web Service

1. New + -> Web Service.
2. Connect repo.
3. Runtime: Docker.
4. Root Directory: backend.
5. Build/Start command: leave empty (Dockerfile handles it).
6. Add environment variables listed above.
7. Add persistent disk mounted at /var/data (1 GB+).
8. Deploy.

### Render Notes

- Health check path: /health
- Token persistence path: /var/data/token.json
- Settings persistence path: /var/data/settings.json
- Uvicorn uses Render PORT automatically via Docker CMD.

### Post-Deploy Verification

1. Open https://<your-render-url>/health
2. Open https://<your-render-url>/ready
3. Open https://<your-render-url>/docs
4. Trigger one test video upload from API to verify Drive + YouTube integration.
