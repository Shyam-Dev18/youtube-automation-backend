import os
import logging
import socket
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from app.services.google_auth import get_google_credentials

logger = logging.getLogger(__name__)

def get_youtube_service():
    socket.setdefaulttimeout(300)  # 5-minute timeout for video uploads
    creds = get_google_credentials()
    return build('youtube', 'v3', credentials=creds)

def upload_video_to_youtube(video_path: str, metadata: dict) -> str:
    """
    Uploads a local video file to YouTube via Resumable Uploads.
    Returns the new YouTube Video ID.
    """
    service = get_youtube_service()
    
    body = {
        'snippet': {
            'title': metadata.get('title', 'Untitled'),
            'description': metadata.get('description', ''),
            'tags': metadata.get('tags', []),
            'categoryId': '22'
        },
        'status': {
            'privacyStatus': 'private',
            'selfDeclaredMadeForKids': False
        }
    }
    
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype='video/*')
    
    request = service.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )
    
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            logger.info(f"Upload progress: {int(status.progress() * 100)}%")
        
    video_id = response.get("id")
    if not video_id:
        raise RuntimeError("YouTube API returned no video ID")
    
    return video_id
