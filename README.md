# YouTube Automation Platform

Clean local-first setup for YouTube upload automation.

Backend is a standalone FastAPI service. Upload processing runs inside FastAPI with asyncio + BackgroundTasks.

## Project Structure

- backend: API, upload flow, tests
- frontend: optional React dashboard

## Quick Start

## 1. Start Backend (Standalone)

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Update .env with:

- SUPABASE_URL
- SUPABASE_KEY
- GOOGLE_CREDENTIALS_FILE
- GOOGLE_TOKEN_FILE
- BACKEND_API_KEY (recommended)

Initialize Google token:

```bash
python scripts/setup_google_auth.py
```

Run backend:

```bash
./scripts/start_all.sh
```

Check backend:

- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/ready
- http://127.0.0.1:8000/docs

## 2. Start Frontend (Optional)

```bash
cd frontend
npm install
npm run dev
```

Frontend URL:

- http://127.0.0.1:5173

## Testing

Backend tests:

```bash
cd backend
source venv/bin/activate
pytest -q
```

Quick smoke test:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
```

## API Endpoints

- /api/videos
- /api/metadata
- /api/upload
- /api/settings

## Response Envelope

- Success: success, message, data, meta
- Error: success=false, error.code, error.message, error.details, error.request_id

## Deploy Backend on Render

Backend Docker + Render blueprint files are in backend/.

Start from the deployment guide in backend/README.md under "Deploy Backend on Render".

## License

See LICENSE.
