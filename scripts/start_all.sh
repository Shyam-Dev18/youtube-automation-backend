#!/bin/bash

# YouTube AI Automation - Unified Startup Script
# This starts both the FastAPI server and the Celery worker in one terminal.

# Kill background processes on exit
trap "kill 0" EXIT

echo "🚀 Starting YouTube AI Automation Suite..."

source venv/bin/activate

# 1. Start Celery Worker in background
echo "📦 Starting Celery Worker..."
celery -A app.workers.celery_app worker --loglevel=info > celery.log 2>&1 &

# 2. Start FastAPI Server
echo "🌐 Starting FastAPI Server at http://localhost:8000..."
uvicorn app.main:app --host 0.0.0.0 --port 8000
