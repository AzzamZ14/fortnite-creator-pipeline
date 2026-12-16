#!/bin/bash
# One-time: push code, seed the `data` branch with today's data, add secrets, start the daily job.
cd "$(dirname "$0")"
exec > >(tee cloud_setup.log) 2>&1
set -e
source .venv/bin/activate
export PYTHONPATH=src
echo "== Tests"; pytest -q
echo "== Push code"
git add -A
git commit -q -m "Daily collection via GitHub Actions + data branch; prune removed channels; slimmer raw records

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uy9QKuY9nVWQ1pgH717VyL" || true
git push -q origin main
REPO=$(git remote get-url origin)
if ! git ls-remote --exit-code origin data >/dev/null 2>&1; then
  echo "== Seed data branch from local data"
  tmp=$(mktemp -d)
  mkdir -p "$tmp/raw" "$tmp/state"
  cp -R data/raw/. "$tmp/raw/"
  cp state/state.json "$tmp/state/state.json"
  python scripts/slim_raw.py "$tmp/raw"
  find "$tmp/raw" -name '*.jsonl' -exec gzip -9 {} \;
  printf "# data branch\nDaily raw snapshots (gzipped JSONL) and pipeline state, written by the daily-collect workflow.\n" > "$tmp/README.md"
  ( cd "$tmp" && git init -q -b data && git add -A && git -c user.name="Azzam Zahid" -c user.email="azzam.zahid14@gmail.com" commit -q -m "Seed data from first local runs" && git -c http.postBuffer=524288000 push -q "$REPO" data )
  du -sh "$tmp/raw"
fi
echo "== Secrets"
set -a; source .env; set +a
gh secret set YOUTUBE_API_KEY --body "$YOUTUBE_API_KEY"
[ -n "$YT_OAUTH_REFRESH_TOKEN" ] && gh secret set YT_OAUTH_CLIENT_ID --body "$YT_OAUTH_CLIENT_ID" \
  && gh secret set YT_OAUTH_CLIENT_SECRET --body "$YT_OAUTH_CLIENT_SECRET" \
  && gh secret set YT_OAUTH_REFRESH_TOKEN --body "$YT_OAUTH_REFRESH_TOKEN"
echo "== Start first cloud run"
gh workflow run daily-collect
sleep 8
RUN_ID=$(gh run list --workflow daily-collect -L 1 --json databaseId -q '.[0].databaseId')
gh run watch "$RUN_ID" --exit-status --interval 10
echo "== Pull data locally and build warehouse"
make report
echo "== CLOUD SETUP COMPLETE"
