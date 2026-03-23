import os
import logging
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from app.core.config import settings
from app.services.google_auth import get_google_credentials

logger = logging.getLogger(__name__)

def get_youtube_service():
    creds = get_google_credentials()
    return build('youtube', 'v3', credentials=creds)

def upload_video_to_youtube(video_path: str, metadata: dict, privacy: str = "private") -> str:
    """
    Uploads a local video file to YouTube via Resumable Uploads.
    Returns the new YouTube Video ID.
    """
    service = get_youtube_service()

    category_id = str(metadata.get("category_id") or settings.DEFAULT_VIDEO_CATEGORY_ID or "22")
    default_language = settings.DEFAULT_VIDEO_LANGUAGE or None
    default_location = settings.DEFAULT_VIDEO_LOCATION or None
    default_made_for_kids = bool(settings.DEFAULT_MADE_FOR_KIDS)
    
    body = {
        'snippet': {
            'title': metadata.get('title', 'Untitled'),
            'description': metadata.get('description', ''),
            'tags': metadata.get('tags', []),
            'categoryId': category_id,
        },
        'status': {
            'privacyStatus': privacy,
            'selfDeclaredMadeForKids': bool(metadata.get('made_for_kids', default_made_for_kids)),
        }
    }

    if default_language:
        body['snippet']['defaultLanguage'] = default_language

    if default_location:
        body['recordingDetails'] = {'locationDescription': default_location}
    
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype='video/*')
    
    request = service.videos().insert(
        part="snippet,status,recordingDetails",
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
