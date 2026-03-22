"""
Seed script: insert a test video into Supabase for manual or E2E testing.

Usage:
    python tests/seed/insert_video.py
    python tests/seed/insert_video.py --drive-id YOUR_DRIVE_FILE_ID
"""
import os
import sys
import argparse
import uuid
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from app.db.client import get_supabase_client

DEFAULTS = {
    "title": "Test Upload Video",
    "description": "This is a test description for the upload pipeline.",
    "tags": ["test", "automation", "pipeline"],
}


def insert_video(drive_file_id: str) -> str:
    supabase = get_supabase_client()
    video_id = str(uuid.uuid4())
    video_data = {
        "id": video_id,
        "drive_file_id": drive_file_id,
        **DEFAULTS,
        "status": "pending_review",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "youtube_video_id": None,
        "upload_started_at": None,
        "upload_completed_at": None,
        "last_error": None,
    }
    response = supabase.table("videos").insert(video_data).execute()
    if not response.data:
        print("Error: failed to insert video")
        sys.exit(1)
    return video_id


def main():
    parser = argparse.ArgumentParser(description="Seed a test video into Supabase")
    parser.add_argument("--drive-id", type=str, default=None, help="Google Drive File ID")
    args = parser.parse_args()

    drive_id = args.drive_id
    if not drive_id:
        drive_id = input("Google Drive File ID: ").strip()
    if not drive_id:
        print("Error: Drive File ID is required")
        sys.exit(1)

    video_id = insert_video(drive_id)
    print(f"Inserted video: {video_id}")
    print(f"Status: pending_review")
    print(f"Open http://localhost:5173/ to review and upload")


if __name__ == "__main__":
    main()
