# YouTube AI Automation Backend

This project provides a robust FastAPI and Celery-based backend for automating YouTube video uploads. It fetches videos from Google Drive, allows AI metadata rewriting via Gemini, and handles resilient background uploading to YouTube using exponential backoff retries.

## Prerequisites

1. **Python 3.12+**
2. **Supabase Account**: You need a running Supabase project with the schema defined in `scripts/schema.sql`.
3. **Google Cloud Console**:
   - Enable **Google Drive API** and **YouTube Data API v3**.
   - Create an **OAuth 2.0 Web/Desktop Client ID** and download the JSON file as `client_secrets.json` into this directory.
4. **Gemini API Key**: From Google AI Studio.
5. **Redis Server**: Locally or via a cloud provider like Upstash.

## Setup & Configuration

1. **Install dependencies**:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Environment Variables**:
   Copy `.env.example` to `.env` and fill in your Supabase variables, Gemini Key, and Redis URL. Make sure `REDIS_URL` matches your host perfectly (use `rediss://...` with `?ssl_cert_reqs=CERT_NONE` if using Upstash TLS).

3. **Authenticate Google OAuth**:
   Run the setup script to log in via your browser and generate the `token.json` file.
   ```bash
   python scripts/setup_google_auth.py
   ```

## Running the Application

### Option A: Unified Local Startup (Recommended for Dev)
You can now start both the API and the background worker in a single terminal:
```bash
source venv/bin/activate
chmod +x scripts/start_all.sh
./scripts/start_all.sh
```
This script handles the process lifecycle and logs the worker output to `celery.log`.

### Option B: Docker Compose (Recommended for Deployment)
To run the entire suite (including a local Redis instance) in a single command:
```bash
docker-compose up --build
```

## Testing the Pipeline

1. **Upload a test video** manually to your Google Drive to get a File ID.
2. **Seed the Database**: 
   ```bash
   python tests/seed/insert_video.py
   ```
3. **Review and Upload**: Open `http://localhost:8000/` in your browser.
   - Click **Sanitize** to clean the text and append tags.
   - Click **Approve & Upload** to dispatch the job.
