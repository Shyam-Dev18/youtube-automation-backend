import os
import logging
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from app.core.config import settings

logger = logging.getLogger(__name__)

# Scopes needed for Drive (read) and YouTube (upload)
SCOPES = [
    'https://www.googleapis.com/auth/drive.readonly',
    'https://www.googleapis.com/auth/youtube.upload'
]

def refresh_credentials(creds: Credentials) -> Credentials:
    """
    Refresh Google OAuth2 credentials and save to file.
    
    Args:
        creds: Credentials object to refresh
    
    Returns:
        Refreshed credentials
    
    Raises:
        ValueError: If credentials cannot be refreshed
    """
    if not creds.refresh_token:
        raise ValueError("No refresh token available. Please re-authorize the application.")
    
    try:
        creds.refresh(Request())
        logger.info("✓ Google credentials refreshed successfully")
        
        # Save refreshed token
        try:
            with open(settings.GOOGLE_TOKEN_FILE, 'w') as token_file:
                token_file.write(creds.to_json())
            logger.debug(f"Saved refreshed credentials to {settings.GOOGLE_TOKEN_FILE}")
        except IOError as e:
            logger.error(f"Failed to save refreshed credentials: {str(e)}")
            raise ValueError(f"Failed to save credentials: {str(e)}")
        
        return creds
    except Exception as e:
        logger.error(f"Failed to refresh Google credentials: {str(e)}")
        raise ValueError(f"Credential refresh failed: {str(e)}")


def get_google_credentials() -> Credentials:
    """
    Get valid Google OAuth2 credentials, refreshing if necessary.
    
    Returns:
        Valid Credentials object
    
    Raises:
        ValueError: If credentials cannot be found or validated
    """
    creds = None
    
    # Check if token file exists
    if not os.path.exists(settings.GOOGLE_TOKEN_FILE):
        raise ValueError(
            f"Google credentials token not found at {settings.GOOGLE_TOKEN_FILE}. "
            "Please run `python scripts/setup_google_auth.py` to authorize the application."
        )
    
    try:
        # Load credentials from file
        creds = Credentials.from_authorized_user_file(settings.GOOGLE_TOKEN_FILE, SCOPES)
        logger.debug("Loaded Google credentials from file")
    except Exception as e:
        logger.error(f"Failed to load credentials from file: {str(e)}")
        raise ValueError(f"Invalid credentials file: {str(e)}")
    
    # Refresh if expired
    if creds and creds.expired:
        if creds.refresh_token:
            logger.info("Credentials expired, attempting refresh...")
            creds = refresh_credentials(creds)
        else:
            logger.error("Credentials expired but no refresh token available")
            raise ValueError(
                "Credentials have expired and cannot be refreshed. "
                "Please run `python scripts/setup_google_auth.py` again."
            )
    
    # Final validation
    if not creds or not creds.valid:
        logger.error("Google credentials are invalid or missing")
        raise ValueError(
            f"Valid Google credentials not found at {settings.GOOGLE_TOKEN_FILE}. "
            "Please run `python scripts/setup_google_auth.py` to authorize the application."
        )
    
    logger.debug("✓ Google credentials valid and ready")
    return creds


def validate_google_auth_config() -> tuple:
    """
    Validate that Google authentication is properly configured.
    
    Returns:
        Tuple of (is_valid: bool, error_message: str)
    """
    # Check credentials file
    if not os.path.exists(settings.GOOGLE_CREDENTIALS_FILE):
        return False, f"Google credentials file not found: {settings.GOOGLE_CREDENTIALS_FILE}"
    
    if not os.path.exists(settings.GOOGLE_TOKEN_FILE):
        return False, f"Google token file not found: {settings.GOOGLE_TOKEN_FILE}. Run setup_google_auth.py first."
    
    #Try to load and validate credentials
    try:
        creds = get_google_credentials()
        if not creds.valid:
            return False, "Google credentials are invalid"
        return True, "Google authentication configured correctly"
    except ValueError as e:
        return False, str(e)
    except Exception as e:
        return False, f"Unexpected error validating Google auth: {str(e)}"

