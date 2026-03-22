import os
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from app.core.config import settings

# Scopes needed for Drive (read) and YouTube (upload)
SCOPES = [
    'https://www.googleapis.com/auth/drive.readonly',
    'https://www.googleapis.com/auth/youtube.upload'
]

def get_google_credentials():
    creds = None
    if os.path.exists(settings.GOOGLE_TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(settings.GOOGLE_TOKEN_FILE, SCOPES)
    
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(settings.GOOGLE_TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
            
    if not creds or not creds.valid:
        raise ValueError(
            f"Valid Google credentials not found at {settings.GOOGLE_TOKEN_FILE}. "
            "Please run `python scripts/setup_google_auth.py` locally to authorize the application."
        )
        
    return creds
