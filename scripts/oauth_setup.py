"""Sign in once with Google and save the YouTube Analytics credentials into .env (never printed)."""
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

ROOT = Path(__file__).resolve().parents[1]
SCOPES = ["https://www.googleapis.com/auth/yt-analytics.readonly"]

flow = InstalledAppFlow.from_client_secrets_file(str(ROOT / "scripts" / "client_secret.json"), SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

values = {
    "YT_OAUTH_CLIENT_ID": creds.client_id,
    "YT_OAUTH_CLIENT_SECRET": creds.client_secret,
    "YT_OAUTH_REFRESH_TOKEN": creds.refresh_token,
}
env = ROOT / ".env"
lines = env.read_text().splitlines() if env.exists() else []
seen = set()
for i, line in enumerate(lines):
    key = line.split("=", 1)[0]
    if key in values:
        lines[i] = f"{key}={values[key]}"
        seen.add(key)
lines += [f"{k}={v}" for k, v in values.items() if k not in seen]
env.write_text("\n".join(lines) + "\n")
print("Saved YouTube Analytics sign-in to .env")
