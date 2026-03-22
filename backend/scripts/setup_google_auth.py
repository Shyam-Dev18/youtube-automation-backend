import os
import sys

# Append parent dir so app imports correctly resolve when run manually from scripts folder
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google_auth_oauthlib.flow import InstalledAppFlow
from app.core.config import settings
from app.services.google_auth import SCOPES

def main():
    if not os.path.exists(settings.GOOGLE_CREDENTIALS_FILE):
        print(f"Error: Client secrets file not found at {settings.GOOGLE_CREDENTIALS_FILE}")
        print("Please download your OAuth 2.0 Web/Desktop client credentials from Google Cloud Console.")
        sys.exit(1)

    print("Initiating local server port validation against Google Identity APIs...")
    flow = InstalledAppFlow.from_client_secrets_file(settings.GOOGLE_CREDENTIALS_FILE, SCOPES)
    creds = flow.run_local_server(port=0)
    
    with open(settings.GOOGLE_TOKEN_FILE, 'w') as token:
        token.write(creds.to_json())
        
    print(f"Success! Authorized identity token securely saved to '{settings.GOOGLE_TOKEN_FILE}'.")
    print("Your backend services inside Celery and FastAPI correspond safely using native refreshed authorization.")

if __name__ == "__main__":
    main()
