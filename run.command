#!/bin/bash
# Pull the latest daily data from GitHub and rebuild the warehouse.
cd "$(dirname "$0")"
exec > >(tee run.log) 2>&1
source .venv/bin/activate
make report
echo "== RUN COMPLETE"
