"""One-time helper: sign in with your YouTube account and print a refresh token.

1. Google Cloud Console -> APIs & Services -> enable "YouTube Analytics API"
2. Create OAuth client ID (type: Desktop app), download it as client_secret.json next to this script
3. pip install google-auth-oauthlib && python scripts/get_refresh_token.py
4. Put the printed values in .env (and GitHub Actions secrets)
"""
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/yt-analytics.readonly"]

flow = InstalledAppFlow.from_client_secrets_file(str(Path(__file__).with_name("client_secret.json")), SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print(f"YT_OAUTH_CLIENT_ID={creds.client_id}")
print(f"YT_OAUTH_CLIENT_SECRET={creds.client_secret}")
print(f"YT_OAUTH_REFRESH_TOKEN={creds.refresh_token}")
