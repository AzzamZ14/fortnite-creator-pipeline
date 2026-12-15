#!/bin/bash
# One-time Google sign-in for your channel's private analytics, then pulls them.
cd "$(dirname "$0")"
exec > >(tee oauth.log) 2>&1
set -e
source .venv/bin/activate
export SSL_CERT_FILE="$(python -c 'import certifi; print(certifi.where())')"
export REQUESTS_CA_BUNDLE="$SSL_CERT_FILE"
pip install -q google-auth-oauthlib
echo "== A browser window will open. Sign in with the Google account that owns Catx11 and click Allow."
python scripts/oauth_setup.py
echo "== Pulling your channel analytics"
make own
echo "== OAUTH COMPLETE"
