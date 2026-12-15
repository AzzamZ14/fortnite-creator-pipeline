#!/bin/bash
# One-click setup: fixes Python's SSL certificates, installs, tests, and runs the first collection.
cd "$(dirname "$0")"
exec > >(tee setup.log) 2>&1
set -e
echo "== Setting up virtual environment"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
python --version
pip install --upgrade pip certifi
export SSL_CERT_FILE="$(python -c 'import certifi; print(certifi.where())')"
export REQUESTS_CA_BUNDLE="$SSL_CERT_FILE"
echo "== Installing project"
make install
echo "== Running tests"
make test
echo "== Resolving channels"
make resolve
echo "== First daily collection"
make daily
echo "== SETUP COMPLETE"
