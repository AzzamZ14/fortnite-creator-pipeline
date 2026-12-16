#!/bin/bash
cd "$(dirname "$0")"
exec > >(tee discover.log) 2>&1
source .venv/bin/activate
export SSL_CERT_FILE="$(python -c 'import certifi; print(certifi.where())')" REQUESTS_CA_BUNDLE="$(python -c 'import certifi; print(certifi.where())')"
set -a; source .env; set +a
export PYTHONPATH=src
echo "== Discovering channels"
python scripts/discover_channels.py
echo "== Daily collection with new channels"
make daily
echo "== Building warehouse"
make transform
echo "== DISCOVER COMPLETE"
