#!/bin/bash
cd "$(dirname "$0")"
exec > >(tee check.log) 2>&1
source .venv/bin/activate
set -a; source .env; set +a
export PYTHONPATH=src SSL_CERT_FILE="$(python -c 'import certifi; print(certifi.where())')"
python scripts/check_own.py
echo "== CHECK COMPLETE"
