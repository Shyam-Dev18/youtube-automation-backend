# Test Seed Data

This folder contains scripts and data for seeding the database during testing.

## Usage

```bash
# From the project root, with venv activated:
source venv/bin/activate

# Insert a test video (prompts for Drive File ID):
python tests/seed/insert_video.py

# Insert a test video with a specific Drive File ID:
python tests/seed/insert_video.py --drive-id YOUR_DRIVE_FILE_ID
```

## What it does

1. Connects to your Supabase instance (using `.env` credentials).
2. Inserts a single video row with status `pending_review` and explicit nulls for `youtube_video_id`, `upload_started_at`, `upload_completed_at`, and `last_error`.
3. Prints the new video ID for use in further testing.

## Running the full E2E pipeline

After seeding, use the E2E script:

```bash
python scripts/run_e2e.py
```

Or start the FastAPI server (`uvicorn app.main:app --reload`) and use the frontend UI at `http://localhost:5173/`.
