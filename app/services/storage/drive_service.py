import os
import io
import logging
import socket
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from app.services.google_auth import get_google_credentials

logger = logging.getLogger(__name__)

def get_drive_service():
    """Build and return the Drive API service."""
    socket.setdefaulttimeout(300)  # 5-minute timeout for network operations
    creds = get_google_credentials()
    return build('drive', 'v3', credentials=creds)

def download_video_from_drive(file_id: str, dest_path: str) -> str:
    """Download a file from Google Drive. Raises on failure."""
    service = get_drive_service()
    request = service.files().get_media(fileId=file_id)
    
    with io.FileIO(dest_path, 'wb') as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            status, done = downloader.next_chunk()
            if status:
                logger.info(f"Download progress: {int(status.progress() * 100)}%")
            
    return dest_path
