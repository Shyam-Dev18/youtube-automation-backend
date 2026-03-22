# YouTube AI Automation Monorepo

This repository is now split into two clean top-level apps:

- backend/: FastAPI + Celery + tests + backend scripts
- frontend/: Vite + React dashboard

## Folder Structure

- backend/
  - app/
  - tests/
  - scripts/
  - Dockerfile
  - docker-compose.yml
  - requirements.txt
  - pyproject.toml
- frontend/
  - src/
  - package.json

## Run Locally

### 1) Start backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
./scripts/start_all.sh
```

### 2) Start frontend (new terminal)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

### 3) Optional: backend via Docker

```bash
cd backend
docker-compose up --build
```
