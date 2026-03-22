#!/bin/bash

# YouTube AI Automation - Unified Startup Script
# This starts both the FastAPI server and the Celery worker in one terminal.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$BACKEND_DIR"
mkdir -p logs

# Kill background processes on exit
trap "kill 0" EXIT

echo "🚀 Starting YouTube AI Automation Suite..."

if [ -f "venv/bin/activate" ]; then
	source venv/bin/activate
elif [ -f "../venv/bin/activate" ]; then
	source ../venv/bin/activate
else
	echo "❌ No virtual environment found. Create one in backend/venv or repo-root venv/"
	exit 1
fi

# 1. Start Celery Worker in background
echo "📦 Starting Celery Worker..."
celery -A app.workers.celery_app worker --loglevel=info > logs/celery.log 2>&1 &

# 2. Start FastAPI Server
echo "🌐 Starting FastAPI Server at http://localhost:8000..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 2>&1 | tee -a logs/backend.log
