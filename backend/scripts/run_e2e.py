import asyncio
import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.client import get_supabase_client
from app.workers.upload_worker import process_upload_worker_task

def main():
    video_id = "0febefc1-de40-48f0-8ce3-c86ba5d8045f"
    supabase = get_supabase_client()
    
    print(f"[{time.strftime('%X')}] Preparing video {video_id} for upload...")
    # Explicitly shift state to ready_to_upload to bypass REST constraints for automated testing
    supabase.table("videos").update({"status": "ready_to_upload"}).eq("id", video_id).execute()
    
    print(f"[{time.strftime('%X')}] Dispatching in-process upload task...")
    video_row = supabase.table("videos").select("*").eq("id", video_id).execute().data[0]
    metadata = {'title': video_row.get('title'), 'description': video_row.get('description'), 'tags': video_row.get('tags')}
    asyncio.run(process_upload_worker_task(video_id, video_row['drive_file_id'], metadata))
    
    print(f"[{time.strftime('%X')}] Polling Supabase for backend status machine transitions...")
    max_loops = 60 # 5 mins max
    for _ in range(max_loops):
        res = supabase.table("videos").select("status").eq("id", video_id).execute()
        if res.data:
            current_status = res.data[0]['status']
            print(f"[{time.strftime('%X')}] Status is now: {current_status}")
            
            if current_status in ('uploaded', 'failed'):
                print(f"[{time.strftime('%X')}] Pipeline finished with final status: {current_status}")
                break
        time.sleep(5)
    else:
        print("Timeout waiting for final pipeline state.")

if __name__ == "__main__":
    main()
