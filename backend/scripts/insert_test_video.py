import os
import sys

# Append parent dir so app imports correctly resolve when run manually from scripts folder
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.client import get_supabase_client
import uuid
from datetime import datetime, timezone

def insert_test_video(drive_file_id: str):
    """
    Inserts a mock pending video into Supabase.
    You must provide a real Google Drive file ID of a video you own or have access to.
    """
    supabase = get_supabase_client()
    
    video_data = {
        "id": str(uuid.uuid4()),
        "drive_file_id": drive_file_id,
        "title": "My Awesome Test Video Generator",
        "description": "This is a placeholder description that the AI can rewrite.",
        "tags": ["test", "ai", "automation"],
        "status": "pending_review",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "youtube_video_id": None,
        "upload_started_at": None,
        "upload_completed_at": None,
        "last_error": None,
    }
    response = supabase.table("videos").insert(video_data).execute()
    
    if response.data:
        print("Successfully inserted test video!")
        print(f"Video ID: {response.data[0]['id']}")
        print("Status: pending_review")
        print("\nYou can now open the UI at http://localhost:5173/ to see this video and process it!")
    else:
        print("Failed to insert video.")

if __name__ == "__main__":
    print("=== Supabase Test Video Seeder ===")
    print("Please enter a valid Google Drive File ID for a video file.")
    print("(You can get this from the Drive share link: https://drive.google.com/file/d/<FILE_ID>/view)")
    drive_id = input("Drive File ID: ").strip()
    
    if drive_id:
        insert_test_video(drive_id)
    else:
        print("Error: Drive File ID cannot be empty.")
